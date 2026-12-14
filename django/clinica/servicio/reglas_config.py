from datetime import date, datetime, timezone
from clinica.servicio.excepciones import ReglaNegocioError

# Parámetros de reglas de negocio (RN-02, RN-08)
MIN_DIAS_RECONSULTA = 3
MAX_DIAS_RECONSULTA = 5
MIN_DIAS_AVISO_AUSENCIA = 7
MAX_DIAS_AVISO_AUSENCIA = 14

# Máquinas de estado ligeras (diccionarios de transiciones válidas)
TRANSICIONES_CITA = {
    "PROGRAMADA": {"EN_CURSO", "COMPLETADA", "NO_ASISTIO", "REPROGRAMADA", "CANCELADA"},
    "EN_CURSO": {"COMPLETADA", "CANCELADA"},
    "NO_ASISTIO": {"REPROGRAMADA", "CANCELADA"},
    "COMPLETADA": set(),
    "REPROGRAMADA": set(),
    "CANCELADA": set(),
}

TRANSICIONES_AUSENCIA = {
    "PENDIENTE": {"APROBADA", "RECHAZADA", "CANCELADA"},
    "APROBADA": {"CANCELADA"},
    "RECHAZADA": set(),
    "CANCELADA": set(),
}

TRANSICIONES_RECETA = {
    "EMITIDA": {"PARCIAL", "COMPLETADA", "ANULADA", "VENCIDA"},
    "PARCIAL": {"COMPLETADA", "ANULADA", "VENCIDA"},
    "COMPLETADA": set(),
    "ANULADA": set(),
    "VENCIDA": set(),
}


def validar_transicion(
    estado_actual: str,
    nuevo_estado: str,
    tabla_transiciones: dict[str, set[str]],
    entidad: str,
) -> None:
    """Valida que el cambio de estado pertenezca a la máquina de estados permitida."""
    permitidos = tabla_transiciones.get(estado_actual, set())
    if nuevo_estado not in permitidos:
        raise ReglaNegocioError(
            f"Transición no permitida en {entidad}: '{estado_actual}' -> '{nuevo_estado}'."
        )


class RelojSistema:
    """Reloj de producción basado en la hora UTC del sistema."""

    def ahora(self) -> datetime:
        return datetime.now(timezone.utc)

    def hoy(self) -> date:
        return self.ahora().date()


class RelojFijo:
    """Reloj determinista para pruebas unitarias sin dependencia del reloj real."""

    def __init__(self, momento: datetime):
        self._momento = momento

    def ahora(self) -> datetime:
        return self._momento

    def hoy(self) -> date:
        return self._momento.date()
