"""Flask application factory and HTTP routes."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_file
from werkzeug.exceptions import HTTPException

from . import db
from .catalog import catalog_by_id, load_catalog
from .pdf import build_pdf
from .pricing import ValidationError, calculate_pricing, normalize_client_name

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def create_app(test_config=None) -> Flask:
    app = Flask(
        __name__,
        template_folder=str(PROJECT_ROOT / "templates"),
        static_folder=str(PROJECT_ROOT / "static"),
    )
    app.config.from_mapping(
        DATABASE=str(PROJECT_ROOT / "data" / "proposals.sqlite3"),
        CATALOG=str(PROJECT_ROOT / "data" / "services.csv"),
    )
    if test_config:
        app.config.update(test_config)

    app.config["DATABASE"] = str(app.config["DATABASE"])
    app.config["CATALOG"] = str(app.config["CATALOG"])
    db.init_db(app.config["DATABASE"])

    def current_catalog():
        return load_catalog(app.config["CATALOG"])

    def payload_object() -> dict:
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            raise ValidationError("Request body must be a JSON object.")
        return payload

    def error_response(message: str, status: int = 400):
        return jsonify({"error": message}), status

    @app.get("/")
    def index():
        services = current_catalog()
        return render_template("index.html", services=services)

    @app.get("/api/services")
    def api_services():
        services = current_catalog()
        return jsonify([service.to_public_dict() for service in services])

    @app.post("/api/calculate")
    def api_calculate():
        try:
            payload = payload_object()
            catalog = catalog_by_id(current_catalog())
            pricing = calculate_pricing(payload.get("items"), catalog)
        except ValidationError as exc:
            return error_response(str(exc))
        return jsonify(pricing)

    @app.post("/api/proposals")
    def api_create_proposal():
        try:
            payload = payload_object()
            client_name = normalize_client_name(payload.get("client_name"))
            catalog = catalog_by_id(current_catalog())
            pricing = calculate_pricing(payload.get("items"), catalog)
        except ValidationError as exc:
            return error_response(str(exc))

        saved = db.save_proposal(app.config["DATABASE"], client_name, pricing)
        return jsonify(saved), 201

    @app.get("/api/proposals")
    def api_list_proposals():
        return jsonify(db.list_proposals(app.config["DATABASE"]))

    @app.get("/api/proposals/<int:proposal_id>/pdf")
    def api_proposal_pdf(proposal_id: int):
        proposal = db.get_proposal(app.config["DATABASE"], proposal_id)
        if proposal is None:
            return error_response("Proposal not found.", 404)

        pdf_bytes = build_pdf(proposal)
        return send_file(
            BytesIO(pdf_bytes),
            mimetype="application/pdf",
            as_attachment=True,
            download_name=f"proposal-{proposal_id}.pdf",
            max_age=0,
        )

    @app.errorhandler(HTTPException)
    def handle_http_exception(error: HTTPException):
        if request.path.startswith("/api/"):
            return error_response(error.description or error.name, error.code or 500)
        return error

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000)
