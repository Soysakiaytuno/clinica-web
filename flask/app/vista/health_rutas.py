from flask import Blueprint, jsonify
from sqlalchemy import text
from app.modelos import db

health_bp = Blueprint("health", __name__)


@health_bp.get("/api/health")
def health_check():
    """Valida que Flask y la conexión a PostgreSQL (esquema operaciones) estén activos."""
    try:
        result = db.session.execute(
            text(
                "SELECT 1, EXISTS("
                "SELECT 1 FROM information_schema.schemata WHERE schema_name = 'operaciones'"
                ")"
            )
        ).first()
        schema_ready = bool(result[1]) if result else False
        return (
            jsonify(
                {
                    "status": "ok",
                    "service": "flask",
                    "database": "connected",
                    "schema": "operaciones",
                    "schema_ready": schema_ready,
                }
            ),
            200,
        )
    except Exception as exc:
        return (
            jsonify(
                {
                    "status": "error",
                    "service": "flask",
                    "database": "disconnected",
                    "detail": str(exc),
                }
            ),
            503,
        )
