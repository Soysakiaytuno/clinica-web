from django.db import transaction
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from clinica.auth.auth0_jwt import requires_role
from clinica.repositorio import usuario_repo
from clinica.repositorio.clinica_repo import AdminRepo, AuditoriaRepo, AusenciaRepo
from clinica.repositorio.paginacion import leer_parametros_paginacion
from clinica.servicio import ausencias_service
from clinica.vista.helpers import (
    manejar_errores_dominio,
    obtener_usuario_actual,
    parsear_fecha,
)

ausencia_repo = AusenciaRepo()
auditoria_repo = AuditoriaRepo()
admin_repo = AdminRepo()


def _serializar_ausencia(a) -> dict:
    return {
        "id": str(a.id),
        "personal_id": str(a.personal_id),
        "personal_nombre": a.personal.usuario.nombre_completo,
        "suplente_id": str(a.suplente_id) if a.suplente_id else None,
        "suplente_nombre": a.suplente.usuario.nombre_completo if a.suplente else None,
        "fecha_inicio": a.fecha_inicio.isoformat(),
        "fecha_fin": a.fecha_fin.isoformat(),
        "motivo": a.motivo,
        "estado": a.estado,
        "solicitado_en": a.solicitado_en.isoformat(),
    }


@api_view(["GET", "POST"])
@requires_role("ADMIN", "MEDICO", "ENFERMERIA", "LABORATORIO", "FARMACIA")
@manejar_errores_dominio
def ausencias_coleccion(request):
    if request.method == "GET":
        page, page_size, ordering = leer_parametros_paginacion(request.query_params)
        res = ausencia_repo.listar(
            page=page,
            page_size=page_size,
            ordering=ordering,
            personal_id=request.query_params.get("personal_id"),
            estado=request.query_params.get("estado"),
        )
        res["items"] = [_serializar_ausencia(a) for a in res["items"]]
        return Response(res, status=status.HTTP_200_OK)

    datos = request.data or {}
    usuario = obtener_usuario_actual(request)
    personal = admin_repo.obtener_perfil_personal_por_usuario(usuario.id)
    if personal is None:
        personal = usuario_repo.asegurar_perfil_personal(usuario)
    personal_id = datos.get("personal_id") or str(personal.id)

    ausencia = ausencias_service.solicitar_ausencia(
        ausencia_repo=ausencia_repo,
        personal_id=personal_id,
        fecha_inicio=parsear_fecha(datos.get("fecha_inicio", ""), "fecha_inicio"),
        fecha_fin=parsear_fecha(datos.get("fecha_fin", ""), "fecha_fin"),
        motivo=datos.get("motivo", ""),
    )
    ausencia = ausencia_repo.obtener_por_id(ausencia.id)
    return Response(_serializar_ausencia(ausencia), status=status.HTTP_201_CREATED)


@api_view(["PATCH"])
@requires_role("ADMIN")
@manejar_errores_dominio
def ausencia_resolver(request, ausencia_id):
    usuario = obtener_usuario_actual(request)
    datos = request.data or {}
    with transaction.atomic():
        actualizada = ausencias_service.resolver_ausencia(
            ausencia_repo=ausencia_repo,
            auditoria_repo=auditoria_repo,
            ausencia_id=ausencia_id,
            nuevo_estado=datos.get("estado", ""),
            usuario_admin_id=usuario.id,
            suplente_id=datos.get("suplente_id"),
            motivo=datos.get("motivo", ""),
        )
    actualizada = ausencia_repo.obtener_por_id(actualizada.id)
    return Response(_serializar_ausencia(actualizada), status=status.HTTP_200_OK)
