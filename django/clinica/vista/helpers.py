"""Utilidades compartidas de la capa vista/ de Django (traducción de errores y contexto)."""

from datetime import date, datetime
from functools import wraps
from rest_framework import status
from rest_framework.response import Response

from clinica.auth.auth0_jwt import ROLE_CLAIM
from clinica.repositorio import usuario_repo
from clinica.servicio.excepciones import (
    PermisoDenegadoError,
    RecursoNoEncontradoError,
    ReglaNegocioError,
)


def parsear_fecha_hora(valor: str, campo: str) -> datetime:
    if not valor:
        raise ValueError(f"El campo '{campo}' es obligatorio (ISO-8601).")
    return datetime.fromisoformat(valor.replace("Z", "+00:00"))


def parsear_fecha(valor: str, campo: str) -> date:
    if not valor:
        raise ValueError(f"El campo '{campo}' es obligatorio (YYYY-MM-DD).")
    return date.fromisoformat(valor[:10])


def obtener_rol_jwt(request) -> str:
    payload = getattr(request, "jwt_payload", {}) or {}
    rol = payload.get(ROLE_CLAIM) or payload.get("rol", "")
    return rol.upper() if isinstance(rol, str) else ""


def obtener_usuario_actual(request):
    payload = getattr(request, "jwt_payload", {}) or {}
    sub = payload.get("sub", "")
    usuario = usuario_repo.buscar_usuario_por_sub(sub) if sub else None
    if usuario is None:
        raise PermisoDenegadoError(
            "Usuario no sincronizado en clinica.usuarios; consulte primero GET /api/auth/me."
        )
    if not usuario.activo:
        raise PermisoDenegadoError("La cuenta de usuario se encuentra inactiva.")
    return usuario


def manejar_errores_dominio(fn):
    """Traduce excepciones de dominio de servicio/ a respuestas HTTP estándar."""

    @wraps(fn)
    def wrapper(request, *args, **kwargs):
        try:
            return fn(request, *args, **kwargs)
        except ReglaNegocioError as exc:
            return Response(
                {"error": "Regla de negocio", "mensaje": str(exc)},
                status=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )
        except PermisoDenegadoError as exc:
            return Response(
                {"error": "Acceso denegado", "mensaje": str(exc)},
                status=status.HTTP_403_FORBIDDEN,
            )
        except RecursoNoEncontradoError as exc:
            return Response(
                {"error": "No encontrado", "mensaje": str(exc)},
                status=status.HTTP_404_NOT_FOUND,
            )
        except (ValueError, KeyError, TypeError) as exc:
            return Response(
                {"error": "Solicitud inválida", "mensaje": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

    return wrapper
