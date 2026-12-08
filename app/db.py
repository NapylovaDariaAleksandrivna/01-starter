"""SQLite persistence for immutable proposal snapshots."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS proposals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_name TEXT NOT NULL,
    subtotal_minor INTEGER NOT NULL CHECK (subtotal_minor >= 0),
    discount_rate INTEGER NOT NULL DEFAULT 0 CHECK (discount_rate >= 0),
    discount_minor INTEGER NOT NULL DEFAULT 0 CHECK (discount_minor >= 0),
    total_minor INTEGER NOT NULL CHECK (total_minor >= 0),
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS proposal_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    proposal_id INTEGER NOT NULL REFERENCES proposals(id) ON DELETE RESTRICT,
    service_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity BETWEEN 1 AND 100),
    unit_price_minor INTEGER NOT NULL CHECK (unit_price_minor >= 0),
    line_total_minor INTEGER NOT NULL CHECK (line_total_minor >= 0)
);

CREATE INDEX IF NOT EXISTS idx_proposal_items_proposal_id
    ON proposal_items(proposal_id);
"""


def _connect(database: str) -> sqlite3.Connection:
    database = str(database)
    if database != ":memory:":
        Path(database).expanduser().parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db(database: str) -> None:
    """Create the schema if needed. Existing rows are never deleted."""
    connection = _connect(database)
    try:
        with connection:
            connection.executescript(SCHEMA)
    finally:
        connection.close()


def _proposal_from_rows(proposal_row: sqlite3.Row, item_rows: list[sqlite3.Row]) -> dict:
    return {
        "id": proposal_row["id"],
        "client_name": proposal_row["client_name"],
        "items": [
            {
                "service_id": row["service_id"],
                "name": row["name"],
                "quantity": row["quantity"],
                "unit_price_minor": row["unit_price_minor"],
                "line_total_minor": row["line_total_minor"],
            }
            for row in item_rows
        ],
        "subtotal_minor": proposal_row["subtotal_minor"],
        "discount_rate": proposal_row["discount_rate"],
        "discount_minor": proposal_row["discount_minor"],
        "total_minor": proposal_row["total_minor"],
    }


def save_proposal(database: str, client_name: str, pricing: dict) -> dict:
    """Insert a proposal and its item snapshots in one transaction."""
    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    connection = _connect(database)
    try:
        with connection:
            cursor = connection.execute(
                """
                INSERT INTO proposals (
                    client_name, subtotal_minor, discount_rate,
                    discount_minor, total_minor, created_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    client_name,
                    pricing["subtotal_minor"],
                    pricing["discount_rate"],
                    pricing["discount_minor"],
                    pricing["total_minor"],
                    created_at,
                ),
            )
            proposal_id = int(cursor.lastrowid)
            connection.executemany(
                """
                INSERT INTO proposal_items (
                    proposal_id, service_id, name, quantity,
                    unit_price_minor, line_total_minor
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        proposal_id,
                        item["service_id"],
                        item["name"],
                        item["quantity"],
                        item["unit_price_minor"],
                        item["line_total_minor"],
                    )
                    for item in pricing["items"]
                ],
            )
    finally:
        connection.close()

    return {
        "id": proposal_id,
        "client_name": client_name,
        "items": [dict(item) for item in pricing["items"]],
        "subtotal_minor": pricing["subtotal_minor"],
        "discount_rate": pricing["discount_rate"],
        "discount_minor": pricing["discount_minor"],
        "total_minor": pricing["total_minor"],
    }


def list_proposals(database: str) -> list[dict]:
    """Return stored snapshots without consulting the current catalog."""
    connection = _connect(database)
    try:
        proposal_rows = connection.execute(
            """
            SELECT id, client_name, subtotal_minor, discount_rate,
                   discount_minor, total_minor
            FROM proposals
            ORDER BY id DESC
            """
        ).fetchall()
        item_rows = connection.execute(
            """
            SELECT proposal_id, service_id, name, quantity,
                   unit_price_minor, line_total_minor
            FROM proposal_items
            ORDER BY id
            """
        ).fetchall()
    finally:
        connection.close()

    grouped_items: dict[int, list[sqlite3.Row]] = {}
    for item_row in item_rows:
        grouped_items.setdefault(item_row["proposal_id"], []).append(item_row)

    return [
        _proposal_from_rows(row, grouped_items.get(row["id"], []))
        for row in proposal_rows
    ]


def get_proposal(database: str, proposal_id: int) -> dict | None:
    """Return one saved snapshot or None when the id does not exist."""
    connection = _connect(database)
    try:
        proposal_row = connection.execute(
            """
            SELECT id, client_name, subtotal_minor, discount_rate,
                   discount_minor, total_minor
            FROM proposals
            WHERE id = ?
            """,
            (proposal_id,),
        ).fetchone()
        if proposal_row is None:
            return None
        item_rows = connection.execute(
            """
            SELECT service_id, name, quantity, unit_price_minor, line_total_minor
            FROM proposal_items
            WHERE proposal_id = ?
            ORDER BY id
            """,
            (proposal_id,),
        ).fetchall()
    finally:
        connection.close()

    return _proposal_from_rows(proposal_row, item_rows)
