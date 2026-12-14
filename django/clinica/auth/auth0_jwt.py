import os
from functools import lru_cache, wraps
import jwt
from jwt import PyJWKClient
from rest_framework import status
from rest_framework.response import Response

ROLES_VALIDOS = (
    "ADMIN",
    "MEDICO",
    "ENFERMERIA",
    "LABORATORIO",
    "FARMACIA",
    "PACIENTE",
)

ROLE_CLAIM = "https://clinica-web/rol"


@lru_cache(maxsize=1)
def get_jwks_client() -> PyJWKClient:
    """Obtiene y cachea el cliente JWKS de Auth0 para validar firmas RS256."""
    dominio = os.getenv("AUTH0_DOMAIN", "").strip()
    if not dominio:
        raise ValueError("AUTH0_DOMAIN no está configurado en las variables de entorno.")
    return PyJWKClient(f"https://{dominio}/.well-known/jwks.json")


def _validar_token_bearer(request):
    """Extrae y valida el Bearer JWT RS256. Retorna (payload, error_response)."""
    auth_header = request.headers.get("Authorization", "")
    partes = auth_header.split()
    if len(partes) != 2 or partes[0].lower() != "bearer":
        return None, Response(
            {"error": "Requiere un token", "mensaje": "Falta cabecera Authorization Bearer"},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    token = partes[1]
    dominio = os.getenv("AUTH0_DOMAIN", "").strip()
    audience = os.getenv("AUTH0_AUDIENCE", "").strip()

    try:
        signing_key = get_jwks_client().get_signing_key_from_jwt(token).key
        payload = jwt.decode(
            token,
            signing_key,
            algorithms=["RS256"],
            audience=audience,
            issuer=f"https://{dominio}/",
        )
        return payload, None
    except jwt.ExpiredSignatureError:
        return None, Response(
            {"error": "Token expirado", "mensaje": "El token ha expirado"},
            status=status.HTTP_401_UNAUTHORIZED,
        )
    except jwt.PyJWTError as exc:
        return None, Response(
            {"error": "Token inválido", "mensaje": str(exc)},
            status=status.HTTP_401_UNAUTHORIZED,
        )


def requires_role(*roles_permitidos: str):
    """Decorador DRF que valida JWT RS256 (401) y verifica el rol permitido (403)."""
    roles_normalizados = {rol.upper() for rol in roles_permitidos}

    def decorador(fn):
        @wraps(fn)
        def wrapper(request, *args, **kwargs):
            payload, error_response = _validar_token_bearer(request)
            if error_response is not None:
                return error_response

            request.jwt_payload = payload
            rol_raw = payload.get(ROLE_CLAIM, "") or payload.get("rol", "")
            rol_usuario = rol_raw.upper() if isinstance(rol_raw, str) else ""

            if roles_normalizados and rol_usuario not in roles_normalizados:
                return Response(
                    {"error": "Acceso denegado", "mensaje": "No tiene el rol requerido"},
                    status=status.HTTP_403_FORBIDDEN,
                )

            return fn(request, *args, **kwargs)

        return wrapper

    return decorador
