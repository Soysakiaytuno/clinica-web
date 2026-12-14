from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from clinica.auth.auth0_jwt import requires_role
from clinica.repositorio.clinica_repo import AdminRepo, AuditoriaRepo, CitaRepo, OrdenRepo
from clinica.repositorio.paginacion import leer_parametros_paginacion
from clinica.servicio.excepciones import RecursoNoEncontradoError
from clinica.vista.citas_views import _serializar_cita, _serializar_orden
from clinica.vista.helpers import manejar_errores_dominio, obtener_usuario_actual

admin_repo = AdminRepo()
auditoria_repo = AuditoriaRepo()
cita_repo = CitaRepo()
orden_repo = OrdenRepo()


def _serializar_usuario(u) -> dict:
    return {
        "id": str(u.id),
        "auth0_sub": u.auth0_sub,
        "email": u.email,
        "nombre_completo": u.nombre_completo,
        "rol": u.rol.nombre,
        "activo": u.activo,
        "creado_en": u.creado_en.isoformat(),
    }


def _serializar_evento(e) -> dict:
    return {
        "id": str(e.id),
        "usuario_id": str(e.usuario_id) if e.usuario_id else None,
        "usuario_email": e.usuario.email if e.usuario else None,
        "entidad": e.entidad,
        "entidad_id": str(e.entidad_id) if e.entidad_id else None,
        "accion": e.accion,
        "motivo": e.motivo,
        "detalle_json": e.detalle_json,
        "creado_en": e.creado_en.isoformat(),
    }


@api_view(["GET"])
@requires_role("ADMIN")
@manejar_errores_dominio
def admin_usuarios_lista(request):
    page, page_size, ordering = leer_parametros_paginacion(request.query_params)
    activo_raw = request.query_params.get("activo")
    activo = None
    if activo_raw in ("true", "1", "True"):
        activo = True
    elif activo_raw in ("false", "0", "False"):
        activo = False

    res = admin_repo.listar_usuarios(
        page=page,
        page_size=page_size,
        ordering=ordering,
        rol=request.query_params.get("rol"),
        activo=activo,
        search=(request.query_params.get("search") or "").strip(),
    )
    res["items"] = [_serializar_usuario(u) for u in res["items"]]
    return Response(res, status=status.HTTP_200_OK)


@api_view(["PATCH"])
@requires_role("ADMIN")
@manejar_errores_dominio
def admin_usuario_actualizar(request, usuario_id):
    usuario = admin_repo.obtener_usuario_por_id(usuario_id)
    if usuario is None:
        raise RecursoNoEncontradoError("El usuario solicitado no existe.")
    datos = request.data or {}
    actualizado = admin_repo.actualizar_usuario(
        usuario,
        rol_nombre=datos.get("rol"),
        activo=datos.get("activo"),
    )
    return Response(_serializar_usuario(actualizado), status=status.HTTP_200_OK)


@api_view(["GET"])
@requires_role("ADMIN")
@manejar_errores_dominio
def admin_metricas(request):
    return Response(admin_repo.obtener_metricas(), status=status.HTTP_200_OK)


@api_view(["GET"])
@requires_role("ADMIN")
@manejar_errores_dominio
def admin_auditoria(request):
    page, page_size, ordering = leer_parametros_paginacion(request.query_params)
    res = auditoria_repo.listar(
        page=page,
        page_size=page_size,
        ordering=ordering,
        entidad=request.query_params.get("entidad"),
        accion=request.query_params.get("accion"),
        usuario_id=request.query_params.get("usuario_id"),
        search=(request.query_params.get("search") or "").strip(),
    )
    res["items"] = [_serializar_evento(e) for e in res["items"]]
    return Response(res, status=status.HTTP_200_OK)


@api_view(["GET"])
@requires_role("PACIENTE")
@manejar_errores_dominio
def paciente_resumen(request):
    usuario = obtener_usuario_actual(request)
    perfil = admin_repo.obtener_perfil_paciente_por_usuario(usuario.id)
    if perfil is None:
        raise RecursoNoEncontradoError("Perfil de paciente no encontrado.")

    citas = cita_repo.listar(page=1, page_size=10, paciente_id=perfil.id)
    ordenes = orden_repo.listar(page=1, page_size=10, paciente_id=perfil.id)
    return Response(
        {
            "paciente": {
                "id": str(perfil.id),
                "nombres": perfil.nombres,
                "apellidos": perfil.apellidos,
                "documento_identidad": perfil.documento_identidad,
                "grupo_sanguineo": perfil.grupo_sanguineo,
                "alergias": perfil.alergias,
            },
            "citas_recientes": [_serializar_cita(c) for c in citas["items"]],
            "total_citas": citas["total"],
            "ordenes_recientes": [_serializar_orden(o) for o in ordenes["items"]],
            "total_ordenes": ordenes["total"],
        },
        status=status.HTTP_200_OK,
    )
