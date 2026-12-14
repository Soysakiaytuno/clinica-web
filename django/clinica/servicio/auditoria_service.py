from clinica.servicio.excepciones import ReglaNegocioError


def exigir_motivo_obligatorio(motivo: str, contexto: str = "la operación") -> str:
    """RN-05: exige un motivo explícito no vacío para anulaciones o rectificaciones."""
    motivo_limpio = (motivo or "").strip()
    if not motivo_limpio:
        raise ReglaNegocioError(f"Se requiere un motivo obligatorio para {contexto} (RN-05).")
    return motivo_limpio


def bloquear_borrado_fisico(entidad: str) -> None:
    """RN-05: impide el borrado físico de registros clínicos."""
    raise ReglaNegocioError(
        f"No se permite el borrado físico en {entidad}; utilice anulación con auditoría (RN-05)."
    )


def registrar_evento(
    auditoria_repo,
    usuario_id,
    entidad: str,
    entidad_id,
    accion: str,
    motivo: str = "",
    detalle_json: dict | None = None,
):
    """Registra un evento inmutable en clinica.auditoria_eventos."""
    return auditoria_repo.crear_evento(
        usuario_id=usuario_id,
        entidad=entidad,
        entidad_id=entidad_id,
        accion=accion,
        motivo=(motivo or "").strip(),
        detalle_json=detalle_json or {},
    )
