import os
from django.http import HttpResponse

METODOS_PERMITIDOS = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
CABECERAS_PERMITIDAS = "Authorization, Content-Type"


def _origenes_permitidos() -> set[str]:
    crudo = os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:5173")
    return {
        origen.strip().rstrip("/")
        for origen in crudo.split(",")
        if origen.strip() and origen.strip() != "*"
    }


def _aplicar_cabeceras_cors(response, origin: str, permitidos: set[str]) -> None:
    vary_actual = response.get("Vary", "")
    if "Origin" not in [v.strip() for v in vary_actual.split(",") if v.strip()]:
        response["Vary"] = f"{vary_actual}, Origin".strip(", ")

    if origin and origin.rstrip("/") in permitidos:
        response["Access-Control-Allow-Origin"] = origin
        response["Access-Control-Allow-Methods"] = METODOS_PERMITIDOS
        response["Access-Control-Allow-Headers"] = CABECERAS_PERMITIDAS


class CorsMiddleware:
    """Middleware CORS estricto por whitelist con respuesta 204 en preflight OPTIONS antes de JWT."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        origin = request.headers.get("Origin", "").strip()
        permitidos = _origenes_permitidos()

        if request.method == "OPTIONS":
            response = HttpResponse(status=204)
            _aplicar_cabeceras_cors(response, origin, permitidos)
            return response

        response = self.get_response(request)
        _aplicar_cabeceras_cors(response, origin, permitidos)
        return response
