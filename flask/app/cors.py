import os
from flask import Flask, make_response, request

METODOS_PERMITIDOS = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
CABECERAS_PERMITIDAS = "Authorization, Content-Type"


def _origenes_permitidos() -> set[str]:
    crudo = os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:5173")
    return {
        origen.strip().rstrip("/")
        for origen in crudo.split(",")
        if origen.strip() and origen.strip() != "*"
    }


def _aplicar_cabeceras_cors(response, origin: str, permitidos: set[str]):
    vary_actual = response.headers.get("Vary", "")
    if "Origin" not in [v.strip() for v in vary_actual.split(",") if v.strip()]:
        response.headers["Vary"] = f"{vary_actual}, Origin".strip(", ")

    if origin and origin.rstrip("/") in permitidos:
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Methods"] = METODOS_PERMITIDOS
        response.headers["Access-Control-Allow-Headers"] = CABECERAS_PERMITIDAS
    return response


def configurar_cors(app: Flask) -> None:
    """Registra preflight OPTIONS 204 en before_request (antes de @requires_role) y cabeceras en after_request."""

    @app.before_request
    def responder_preflight_options():
        if request.method == "OPTIONS":
            origin = request.headers.get("Origin", "").strip()
            resp = make_response("", 204)
            return _aplicar_cabeceras_cors(resp, origin, _origenes_permitidos())
        return None

    @app.after_request
    def agregar_headers_cors(response):
        origin = request.headers.get("Origin", "").strip()
        return _aplicar_cabeceras_cors(response, origin, _origenes_permitidos())
