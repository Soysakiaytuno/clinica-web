"""Utilidades compartidas de la capa vista/ de Flask."""

from datetime import date
from functools import wraps
from flask import g, jsonify

from app.servicio.excepciones import (
    PermisoDenegadoError,
    RecursoNoEncontradoError,
    ReglaNegocioError,
)


def obtener_rol_jwt() -> str:
    payload = getattr(g, "jwt_payload", {}) or {}
    rol = payload.get("https://clinica-web/rol", "") or payload.get("rol", "")
    return rol.upper() if isinstance(rol, str) else ""


def parsear_fecha(valor: str | None, campo: str) -> date:
    if not valor:
        raise ValueError(f"El campo '{campo}' es obligatorio (YYYY-MM-DD).")
    return date.fromisoformat(str(valor)[:10])


def manejar_errores_dominio(fn):
    """Traduce excepciones de dominio de servicio/ a respuestas HTTP JSON."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except ReglaNegocioError as exc:
            return jsonify({"error": "Regla de negocio", "mensaje": str(exc)}), 422
        except PermisoDenegadoError as exc:
            return jsonify({"error": "Acceso denegado", "mensaje": str(exc)}), 403
        except RecursoNoEncontradoError as exc:
            return jsonify({"error": "No encontrado", "mensaje": str(exc)}), 404
        except (ValueError, KeyError, TypeError) as exc:
            return jsonify({"error": "Solicitud inválida", "mensaje": str(exc)}), 400

    return wrapper
