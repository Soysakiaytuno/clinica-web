from datetime import date
from clinica.servicio import auditoria_service
from clinica.servicio.excepciones import RecursoNoEncontradoError, ReglaNegocioError
from clinica.servicio.reglas_config import (
    MAX_DIAS_AVISO_AUSENCIA,
    MIN_DIAS_AVISO_AUSENCIA,
    TRANSICIONES_AUSENCIA,
    RelojSistema,
    validar_transicion,
)


def validar_anticipacion_ausencia(fecha_inicio: date, fecha_fin: date, hoy: date) -> None:
    """RN-08: exige aviso con anticipación entre 7 y 14 días y rango de fechas válido."""
    if fecha_fin < fecha_inicio:
        raise ReglaNegocioError("La fecha de fin no puede ser anterior a la fecha de inicio.")

    dias_anticipacion = (fecha_inicio - hoy).days
    if dias_anticipacion < MIN_DIAS_AVISO_AUSENCIA or dias_anticipacion > MAX_DIAS_AVISO_AUSENCIA:
        raise ReglaNegocioError(
            f"La ausencia debe solicitarse con entre {MIN_DIAS_AVISO_AUSENCIA} y "
            f"{MAX_DIAS_AVISO_AUSENCIA} días de anticipación (actual: {dias_anticipacion} días) (RN-08)."
        )


def solicitar_ausencia(
    ausencia_repo,
    personal_id,
    fecha_inicio: date,
    fecha_fin: date,
    motivo: str,
    reloj=None,
):
    """RN-08: registra solicitud de ausencia del personal en estado PENDIENTE."""
    reloj = reloj or RelojSistema()
    motivo_limpio = auditoria_service.exigir_motivo_obligatorio(motivo, "solicitar la ausencia")
    validar_anticipacion_ausencia(fecha_inicio, fecha_fin, reloj.hoy())

    return ausencia_repo.crear(
        personal_id=personal_id,
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        motivo=motivo_limpio,
        estado="PENDIENTE",
    )


def resolver_ausencia(
    ausencia_repo,
    auditoria_repo,
    ausencia_id,
    nuevo_estado: str,
    usuario_admin_id,
    suplente_id=None,
    motivo: str = "",
):
    """RN-08: aprueba (exigiendo suplente) o rechaza una ausencia y registra auditoría."""
    ausencia = ausencia_repo.obtener_por_id(ausencia_id)
    if ausencia is None:
        raise RecursoNoEncontradoError("La solicitud de ausencia no existe.")

    estado_obj = (nuevo_estado or "").upper()
    validar_transicion(ausencia.estado, estado_obj, TRANSICIONES_AUSENCIA, "AusenciaPersonal")

    if estado_obj == "APROBADA" and suplente_id is None:
        raise ReglaNegocioError(
            "Para aprobar una ausencia se debe asignar un suplente (RN-08)."
        )
    if suplente_id is not None and str(suplente_id) == str(ausencia.personal_id):
        raise ReglaNegocioError("El suplente no puede ser la misma persona ausente (RN-08).")

    actualizada = ausencia_repo.actualizar(
        ausencia,
        estado=estado_obj,
        suplente_id=suplente_id,
    )

    auditoria_service.registrar_evento(
        auditoria_repo=auditoria_repo,
        usuario_id=usuario_admin_id,
        entidad="AusenciaPersonal",
        entidad_id=ausencia.id,
        accion=estado_obj,
        motivo=motivo or f"Ausencia marcada como {estado_obj}",
        detalle_json={"suplente_id": str(suplente_id) if suplente_id else None},
    )
    return actualizada
