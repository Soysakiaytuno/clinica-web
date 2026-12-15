from datetime import timedelta
from django.db import transaction
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from clinica.auth.auth0_jwt import requires_role
from clinica.repositorio import usuario_repo
from clinica.repositorio.clinica_repo import AdminRepo, AuditoriaRepo, CitaRepo, OrdenRepo
from clinica.repositorio.paginacion import leer_parametros_paginacion
from clinica.servicio import auditoria_service, citas_service
from clinica.vista.helpers import (
    manejar_errores_dominio,
    obtener_rol_jwt,
    obtener_usuario_actual,
    parsear_fecha_hora,
)

cita_repo = CitaRepo()
orden_repo = OrdenRepo()
auditoria_repo = AuditoriaRepo()
admin_repo = AdminRepo()


def _serializar_cita(c) -> dict:
    return {
        "id": str(c.id),
        "paciente_id": str(c.paciente_id),
        "paciente_nombre": f"{c.paciente.nombres} {c.paciente.apellidos}".strip(),
        "medico_id": str(c.medico_id),
        "medico_nombre": c.medico.usuario.nombre_completo,
        "consulta_origen_id": str(c.consulta_origen_id) if c.consulta_origen_id else None,
        "tipo": c.tipo,
        "estado": c.estado,
        "fecha_hora_programada": c.fecha_hora_programada.isoformat(),
        "fecha_hora_atencion": c.fecha_hora_atencion.isoformat() if c.fecha_hora_atencion else None,
        "motivo_consulta": c.motivo_consulta,
        "diagnostico": c.diagnostico,
        "observaciones": c.observaciones,
    }


def _serializar_orden(o) -> dict:
    return {
        "id": str(o.id),
        "consulta_id": str(o.consulta_id),
        "paciente_id": str(o.paciente_id),
        "paciente_nombre": f"{o.paciente.nombres} {o.paciente.apellidos}".strip(),
        "medico_id": str(o.medico_id),
        "medico_nombre": o.medico.usuario.nombre_completo,
        "tipo": o.tipo,
        "es_controlado": o.es_controlado,
        "firmada": o.firmada,
        "estado": o.estado,
        "descripcion": o.descripcion,
        "indicaciones": o.indicaciones,
        "fecha_emision": o.fecha_emision.isoformat(),
        "fecha_vencimiento": o.fecha_vencimiento.isoformat() if o.fecha_vencimiento else None,
    }


@api_view(["GET", "POST"])
@requires_role("ADMIN", "MEDICO", "ENFERMERIA", "PACIENTE")
@manejar_errores_dominio
def citas_coleccion(request):
    rol = obtener_rol_jwt(request)
    if request.method == "GET":
        page, page_size, ordering = leer_parametros_paginacion(request.query_params)
        paciente_id = request.query_params.get("paciente_id")
        if rol == "PACIENTE":
            usuario = obtener_usuario_actual(request)
            perfil = admin_repo.obtener_perfil_paciente_por_usuario(usuario.id)
            paciente_id = str(perfil.id) if perfil else "00000000-0000-0000-0000-000000000000"

        res = cita_repo.listar(
            page=page,
            page_size=page_size,
            ordering=ordering,
            paciente_id=paciente_id,
            medico_id=request.query_params.get("medico_id"),
            estado=request.query_params.get("estado"),
            tipo=request.query_params.get("tipo"),
            search=(request.query_params.get("search") or "").strip(),
        )
        res["items"] = [_serializar_cita(c) for c in res["items"]]
        return Response(res, status=status.HTTP_200_OK)

    datos = request.data or {}
    usuario = obtener_usuario_actual(request)
    paciente_id = datos.get("paciente_id")
    if rol == "PACIENTE":
        perfil = admin_repo.obtener_perfil_paciente_por_usuario(usuario.id)
        if perfil is None:
            raise ValueError("El usuario paciente no tiene perfil clínico vinculado.")
        paciente_id = str(perfil.id)

    medico_id = datos.get("medico_id")
    if not paciente_id or not medico_id:
        raise ValueError("Los campos 'paciente_id' y 'medico_id' son obligatorios.")

    fecha_prog = parsear_fecha_hora(datos.get("fecha_hora_programada", ""), "fecha_hora_programada")
    tipo = (datos.get("tipo") or "NORMAL").upper()
    if tipo == "RECONSULTA":
        consulta_origen_id = datos.get("consulta_origen_id")
        if not consulta_origen_id:
            raise ValueError("Una RECONSULTA requiere 'consulta_origen_id'.")
        cita = citas_service.crear_reconsulta(
            cita_repo=cita_repo,
            consulta_origen_id=consulta_origen_id,
            medico_id=medico_id,
            fecha_hora_programada=fecha_prog,
            motivo_consulta=datos.get("motivo_consulta", ""),
        )
    else:
        cita = cita_repo.crear(
            paciente_id=paciente_id,
            medico_id=medico_id,
            tipo=tipo,
            estado="PROGRAMADA",
            fecha_hora_programada=fecha_prog,
            motivo_consulta=datos.get("motivo_consulta", ""),
        )
    cita = cita_repo.obtener_por_id(cita.id)
    return Response(_serializar_cita(cita), status=status.HTTP_201_CREATED)


@api_view(["PATCH", "DELETE"])
@requires_role("MEDICO", "ADMIN")
@manejar_errores_dominio
def cita_detalle(request, consulta_id):
    if request.method == "DELETE":
        auditoria_service.bloquear_borrado_fisico("CitaConsulta")

    usuario = obtener_usuario_actual(request)
    datos = request.data or {}
    with transaction.atomic():
        actualizada = citas_service.editar_consulta(
            cita_repo=cita_repo,
            auditoria_repo=auditoria_repo,
            consulta_id=consulta_id,
            usuario_actual_id=usuario.id,
            diagnostico=datos.get("diagnostico"),
            observaciones=datos.get("observaciones"),
            nuevo_estado=datos.get("estado"),
            motivo_rectificacion=datos.get("motivo_rectificacion", ""),
        )
    return Response(_serializar_cita(actualizada), status=status.HTTP_200_OK)


@api_view(["POST"])
@requires_role("MEDICO", "ADMIN")
@manejar_errores_dominio
def cita_anular(request, consulta_id):
    usuario = obtener_usuario_actual(request)
    motivo = (request.data or {}).get("motivo", "")
    with transaction.atomic():
        anulada = citas_service.anular_cita(
            cita_repo=cita_repo,
            auditoria_repo=auditoria_repo,
            consulta_id=consulta_id,
            usuario_actual_id=usuario.id,
            motivo=motivo,
        )
    return Response(_serializar_cita(anulada), status=status.HTTP_200_OK)


@api_view(["POST"])
@requires_role("MEDICO", "ADMIN", "PACIENTE")
@manejar_errores_dominio
def cita_reprogramar(request, consulta_id):
    usuario = obtener_usuario_actual(request)
    datos = request.data or {}
    nueva_fecha = parsear_fecha_hora(datos.get("fecha_hora_programada", ""), "fecha_hora_programada")
    with transaction.atomic():
        nueva = citas_service.reprogramar_cita(
            cita_repo=cita_repo,
            auditoria_repo=auditoria_repo,
            consulta_id=consulta_id,
            nueva_fecha_hora=nueva_fecha,
            usuario_actual_id=usuario.id,
            motivo=datos.get("motivo", ""),
        )
    nueva = cita_repo.obtener_por_id(nueva.id)
    return Response(_serializar_cita(nueva), status=status.HTTP_201_CREATED)


@api_view(["POST"])
@requires_role("MEDICO", "ADMIN")
@manejar_errores_dominio
def crear_reconsulta_view(request):
    datos = request.data or {}
    consulta_origen_id = datos.get("consulta_origen_id")
    medico_id = datos.get("medico_id")
    if not consulta_origen_id or not medico_id:
        raise ValueError("Los campos 'consulta_origen_id' y 'medico_id' son obligatorios.")
    fecha_prog = parsear_fecha_hora(datos.get("fecha_hora_programada", ""), "fecha_hora_programada")
    reconsulta = citas_service.crear_reconsulta(
        cita_repo=cita_repo,
        consulta_origen_id=consulta_origen_id,
        medico_id=medico_id,
        fecha_hora_programada=fecha_prog,
        motivo_consulta=datos.get("motivo_consulta", ""),
    )
    reconsulta = cita_repo.obtener_por_id(reconsulta.id)
    return Response(_serializar_cita(reconsulta), status=status.HTTP_201_CREATED)


@api_view(["GET", "POST"])
@requires_role("ADMIN", "MEDICO", "FARMACIA", "LABORATORIO", "ENFERMERIA", "PACIENTE")
@manejar_errores_dominio
def ordenes_coleccion(request):
    rol = obtener_rol_jwt(request)
    if request.method == "GET":
        page, page_size, ordering = leer_parametros_paginacion(request.query_params)
        paciente_id = request.query_params.get("paciente_id")
        if rol == "PACIENTE":
            usuario = obtener_usuario_actual(request)
            perfil = admin_repo.obtener_perfil_paciente_por_usuario(usuario.id)
            paciente_id = str(perfil.id) if perfil else "00000000-0000-0000-0000-000000000000"

        res = orden_repo.listar(
            page=page,
            page_size=page_size,
            ordering=ordering,
            paciente_id=paciente_id,
            medico_id=request.query_params.get("medico_id"),
            tipo=request.query_params.get("tipo"),
            estado=request.query_params.get("estado"),
            search=(request.query_params.get("search") or "").strip(),
        )
        res["items"] = [_serializar_orden(o) for o in res["items"]]
        return Response(res, status=status.HTTP_200_OK)

    if rol not in ("MEDICO", "ADMIN"):
        return Response(
            {"error": "Acceso denegado", "mensaje": "Solo un médico puede emitir recetas u órdenes"},
            status=status.HTTP_403_FORBIDDEN,
        )

    datos = request.data or {}
    usuario = obtener_usuario_actual(request)
    personal = admin_repo.obtener_perfil_personal_por_usuario(usuario.id)
    if personal is None:
        personal = usuario_repo.asegurar_perfil_personal(usuario)
    medico_id = datos.get("medico_id") or str(personal.id)
    consulta_id = datos.get("consulta_id")
    paciente_id = datos.get("paciente_id")
    tipo = (datos.get("tipo") or "").upper()
    descripcion = (datos.get("descripcion") or "").strip()

    if not all([consulta_id, paciente_id, medico_id, tipo, descripcion]):
        raise ValueError("Se requieren consulta_id, paciente_id, medico_id, tipo y descripcion.")

    es_controlado = bool(datos.get("es_controlado", False))
    orden = orden_repo.crear(
        consulta_id=consulta_id,
        paciente_id=paciente_id,
        medico_id=medico_id,
        tipo=tipo,
        es_controlado=es_controlado,
        firmada=bool(datos.get("firmada", True)),
        estado="EMITIDA",
        descripcion=descripcion,
        indicaciones=datos.get("indicaciones", ""),
    )
    if es_controlado and orden.fecha_vencimiento is None:
        orden = orden_repo.actualizar(
            orden, fecha_vencimiento=orden.fecha_emision.date() + timedelta(days=90)
        )
    orden = orden_repo.obtener_por_id(orden.id)
    return Response(_serializar_orden(orden), status=status.HTTP_201_CREATED)
