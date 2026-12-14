from datetime import datetime
from clinica.servicio import auditoria_service
from clinica.servicio.excepciones import (
    PermisoDenegadoError,
    RecursoNoEncontradoError,
    ReglaNegocioError,
)
from clinica.servicio.reglas_config import (
    MAX_DIAS_RECONSULTA,
    MIN_DIAS_RECONSULTA,
    TRANSICIONES_CITA,
    RelojSistema,
    validar_transicion,
)


def validar_ventana_reconsulta(consulta_origen, fecha_reconsulta: datetime) -> None:
    """RN-02: la reconsulta debe ocurrir entre 3 y 5 días desde fecha_hora_atencion."""
    fecha_base = getattr(consulta_origen, "fecha_hora_atencion", None)
    if fecha_base is None:
        raise ReglaNegocioError(
            "La consulta de origen aún no tiene fecha de atención registrada (RN-02)."
        )

    dias = (fecha_reconsulta.date() - fecha_base.date()).days
    if dias < MIN_DIAS_RECONSULTA or dias > MAX_DIAS_RECONSULTA:
        raise ReglaNegocioError(
            f"La reconsulta debe agendarse entre {MIN_DIAS_RECONSULTA} y "
            f"{MAX_DIAS_RECONSULTA} días desde la consulta inicial (diferencia: {dias} días) (RN-02)."
        )


def verificar_autoria_consulta(consulta, usuario_actual_id) -> None:
    """RN-04: solo el médico autor puede editar su propia consulta."""
    autor_usuario_id = consulta.medico.usuario_id
    if str(autor_usuario_id) != str(usuario_actual_id):
        raise PermisoDenegadoError(
            "No puede editar una consulta registrada por otro médico (RN-04)."
        )


def crear_reconsulta(
    cita_repo,
    consulta_origen_id,
    medico_id,
    fecha_hora_programada: datetime,
    motivo_consulta: str = "",
):
    """RN-02: crea una consulta tipo RECONSULTA enlazada a consulta_origen dentro de 3–5 días."""
    consulta_origen = cita_repo.obtener_por_id(consulta_origen_id)
    if consulta_origen is None:
        raise RecursoNoEncontradoError("La consulta de origen no existe.")

    validar_ventana_reconsulta(consulta_origen, fecha_hora_programada)

    return cita_repo.crear(
        paciente_id=consulta_origen.paciente_id,
        medico_id=medico_id,
        consulta_origen_id=consulta_origen.id,
        tipo="RECONSULTA",
        estado="PROGRAMADA",
        fecha_hora_programada=fecha_hora_programada,
        motivo_consulta=motivo_consulta,
    )


def editar_consulta(
    cita_repo,
    auditoria_repo,
    consulta_id,
    usuario_actual_id,
    diagnostico: str | None = None,
    observaciones: str | None = None,
    nuevo_estado: str | None = None,
    motivo_rectificacion: str = "",
    reloj=None,
):
    """RN-04 y RN-05: edita consulta validando autoría, transición y auditoría si hay rectificación."""
    reloj = reloj or RelojSistema()
    consulta = cita_repo.obtener_por_id(consulta_id)
    if consulta is None:
        raise RecursoNoEncontradoError("La consulta solicitada no existe.")

    verificar_autoria_consulta(consulta, usuario_actual_id)

    cambios = {}
    if nuevo_estado and nuevo_estado != consulta.estado:
        validar_transicion(consulta.estado, nuevo_estado, TRANSICIONES_CITA, "CitaConsulta")
        cambios["estado"] = nuevo_estado
        if nuevo_estado == "COMPLETADA" and consulta.fecha_hora_atencion is None:
            cambios["fecha_hora_atencion"] = reloj.ahora()

    if diagnostico is not None:
        cambios["diagnostico"] = diagnostico
    if observaciones is not None:
        cambios["observaciones"] = observaciones

    if consulta.estado == "COMPLETADA" and (diagnostico is not None or observaciones is not None):
        motivo = auditoria_service.exigir_motivo_obligatorio(
            motivo_rectificacion, "rectificar una consulta completada"
        )
        actualizada = cita_repo.actualizar(consulta, **cambios)
        auditoria_service.registrar_evento(
            auditoria_repo=auditoria_repo,
            usuario_id=usuario_actual_id,
            entidad="CitaConsulta",
            entidad_id=consulta.id,
            accion="RECTIFICAR",
            motivo=motivo,
            detalle_json={"campos_modificados": sorted(cambios.keys())},
        )
        return actualizada

    return cita_repo.actualizar(consulta, **cambios)


def anular_cita(
    cita_repo,
    auditoria_repo,
    consulta_id,
    usuario_actual_id,
    motivo: str,
):
    """RN-05: anula lógicamente una cita sin borrado físico y deja evento de auditoría."""
    motivo_limpio = auditoria_service.exigir_motivo_obligatorio(motivo, "anular la cita")
    consulta = cita_repo.obtener_por_id(consulta_id)
    if consulta is None:
        raise RecursoNoEncontradoError("La cita solicitada no existe.")

    validar_transicion(consulta.estado, "CANCELADA", TRANSICIONES_CITA, "CitaConsulta")
    actualizada = cita_repo.actualizar(consulta, estado="CANCELADA")

    auditoria_service.registrar_evento(
        auditoria_repo=auditoria_repo,
        usuario_id=usuario_actual_id,
        entidad="CitaConsulta",
        entidad_id=consulta.id,
        accion="ANULAR",
        motivo=motivo_limpio,
        detalle_json={"estado_anterior": consulta.estado, "estado_nuevo": "CANCELADA"},
    )
    return actualizada


def reprogramar_cita(
    cita_repo,
    auditoria_repo,
    consulta_id,
    nueva_fecha_hora: datetime,
    usuario_actual_id,
    motivo: str = "",
):
    """RN-06: reprograma una cita no realizada enlazando la nueva cita a consulta_origen."""
    consulta_original = cita_repo.obtener_por_id(consulta_id)
    if consulta_original is None:
        raise RecursoNoEncontradoError("La cita a reprogramar no existe.")

    validar_transicion(
        consulta_original.estado,
        "REPROGRAMADA",
        TRANSICIONES_CITA,
        "CitaConsulta",
    )

    cita_repo.actualizar(consulta_original, estado="REPROGRAMADA")
    nueva_cita = cita_repo.crear(
        paciente_id=consulta_original.paciente_id,
        medico_id=consulta_original.medico_id,
        consulta_origen_id=consulta_original.id,
        tipo="RECONSULTA",
        estado="PROGRAMADA",
        fecha_hora_programada=nueva_fecha_hora,
        motivo_consulta=consulta_original.motivo_consulta,
    )

    auditoria_service.registrar_evento(
        auditoria_repo=auditoria_repo,
        usuario_id=usuario_actual_id,
        entidad="CitaConsulta",
        entidad_id=consulta_original.id,
        accion="REPROGRAMAR",
        motivo=motivo or "Reprogramación de cita no realizada",
        detalle_json={"nueva_cita_id": str(nueva_cita.id)},
    )
    return nueva_cita
