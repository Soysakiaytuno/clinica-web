from app.servicio.excepciones import RecursoNoEncontradoError, ReglaNegocioError

PRIORIDADES_TRIAJE = {"VERDE", "AMARILLO", "NARANJA", "ROJO"}


def exigir_orden_medica_firmada(orden_id, orden_firmada: bool) -> None:
    """RN-09: exige orden médica válida y firmada para procedimientos con medicación o toma de muestras."""
    if orden_id is None or not orden_firmada:
        raise ReglaNegocioError(
            "El procedimiento requiere una orden médica válida y firmada por el médico (RN-09)."
        )


def bloquear_borrado_fisico() -> None:
    """RN-05: impide el borrado físico de registros de enfermería."""
    raise ReglaNegocioError(
        "No se permite el borrado físico de registros de enfermería; utilice anulación con motivo (RN-05)."
    )


def registrar_procedimiento(
    procedimiento_repo,
    paciente_id,
    tipo_procedimiento: str,
    requiere_medicacion: bool = False,
    orden_id=None,
    orden_firmada: bool = False,
    enfermero_id=None,
    prioridad_triaje: str | None = None,
    signos_vitales_json: dict | None = None,
    observaciones: str = "",
):
    """RN-09: registra triaje o procedimiento de enfermería validando orden firmada si aplica."""
    if not (tipo_procedimiento or "").strip():
        raise ReglaNegocioError("El tipo de procedimiento es obligatorio.")

    if prioridad_triaje is not None and prioridad_triaje.upper() not in PRIORIDADES_TRIAJE:
        raise ReglaNegocioError(
            f"Prioridad de triaje inválida: '{prioridad_triaje}'. Permitidas: {sorted(PRIORIDADES_TRIAJE)}."
        )

    if requiere_medicacion:
        exigir_orden_medica_firmada(orden_id, orden_firmada)

    return procedimiento_repo.crear(
        orden_id=orden_id,
        paciente_id=paciente_id,
        enfermero_id=enfermero_id,
        tipo_procedimiento=tipo_procedimiento.strip(),
        prioridad_triaje=prioridad_triaje.upper() if prioridad_triaje else None,
        signos_vitales_json=signos_vitales_json,
        observaciones=observaciones,
        estado="REGISTRADO",
    )


def anular_procedimiento(procedimiento_repo, procedimiento_id, motivo: str):
    """RN-05: anula lógicamente un registro asentado exigiendo motivo obligatorio."""
    motivo_limpio = (motivo or "").strip()
    if not motivo_limpio:
        raise ReglaNegocioError(
            "Se requiere un motivo obligatorio para anular un registro de enfermería (RN-05)."
        )

    procedimiento = procedimiento_repo.obtener_por_id(procedimiento_id)
    if procedimiento is None:
        raise RecursoNoEncontradoError("El procedimiento de enfermería no existe.")

    if procedimiento.estado == "ANULADO":
        raise ReglaNegocioError("El procedimiento ya se encuentra anulado (RN-05).")

    obs_actual = (procedimiento.observaciones or "").strip()
    nueva_obs = f"{obs_actual} | ANULADO: {motivo_limpio}".strip(" |")
    return procedimiento_repo.actualizar(
        procedimiento,
        estado="ANULADO",
        observaciones=nueva_obs,
    )
