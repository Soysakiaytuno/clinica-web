import hmac
import os
from functools import wraps
from rest_framework import status
from rest_framework.response import Response


def requires_internal_key(fn):
    """Protege endpoints internos servicio-a-servicio mediante X-Internal-Service-Key."""

    @wraps(fn)
    def wrapper(request, *args, **kwargs):
        clave_esperada = os.getenv("INTERNAL_SERVICE_KEY", "").strip()
        clave_recibida = request.headers.get("X-Internal-Service-Key", "").strip()

        if not clave_esperada or not clave_recibida or not hmac.compare_digest(clave_recibida, clave_esperada):
            return Response(
                {"error": "No autorizado", "mensaje": "Clave interna de servicio inválida o ausente"},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        return fn(request, *args, **kwargs)

    return wrapper
