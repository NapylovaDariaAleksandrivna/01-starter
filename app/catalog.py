"""Read the service catalog from CSV and convert prices to kopecks once."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from .money import format_rub


@dataclass(frozen=True)
class Service:
    id: int
    name: str
    category: str
    unit_price_minor: int

    @property
    def price_display(self) -> str:
        return format_rub(self.unit_price_minor)

    def to_public_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "unit_price_minor": self.unit_price_minor,
        }


def load_catalog(path: str | Path) -> list[Service]:
    """Load services in CSV order. Raises ValueError for malformed data."""
    catalog_path = Path(path)
    with catalog_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {"id", "name", "category", "price_rub"}
        if reader.fieldnames is None or not required.issubset(reader.fieldnames):
            raise ValueError("Catalog must contain id, name, category and price_rub columns.")

        services: list[Service] = []
        seen_ids: set[int] = set()
        for row_number, row in enumerate(reader, start=2):
            try:
                service_id = int((row.get("id") or "").strip())
                price_rub = int((row.get("price_rub") or "").strip())
            except ValueError as exc:
                raise ValueError(f"Catalog row {row_number} has an invalid number.") from exc

            name = (row.get("name") or "").strip()
            category = (row.get("category") or "").strip()
            if service_id <= 0 or price_rub < 0 or not name or not category:
                raise ValueError(f"Catalog row {row_number} is invalid.")
            if service_id in seen_ids:
                raise ValueError(f"Catalog contains duplicate service id {service_id}.")
            seen_ids.add(service_id)
            services.append(
                Service(
                    id=service_id,
                    name=name,
                    category=category,
                    unit_price_minor=price_rub * 100,
                )
            )

    if not services:
        raise ValueError("Catalog is empty.")
    return services


def catalog_by_id(services: list[Service]) -> dict[int, Service]:
    """Index a catalog by service id."""
    return {service.id: service for service in services}
