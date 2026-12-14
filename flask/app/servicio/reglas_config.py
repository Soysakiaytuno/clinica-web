from datetime import date, datetime, timezone
from decimal import Decimal
from app.servicio.excepciones import ReglaNegocioError

# Parámetros de reglas de negocio (RN-01, RN-03, RN-07, RN-11)
MAX_DIAS_RECETA_CONTROLADA = 90
HORA_LIMITE_MUESTRAS = 12
HORA_LIMITE_MUESTRAS_RUTINA = HORA_LIMITE_MUESTRAS  # Alias retrocompatible
DIAS_ALERTA_VENCIMIENTO = 90
MIN_PORCENTAJE_AJUSTE = Decimal("0.10")
MAX_PORCENTAJE_AJUSTE = Decimal("0.20")
PORCENTAJE_AJUSTE_FARMACIA = Decimal("0.15")  # Parametrizable entre 0.10 y 0.20

# Máquina de estados ligera para MuestraLab (RN-03, RN-10)
TRANSICIONES_MUESTRA = {
    "PENDIENTE": {"TOMADA", "RECHAZADA"},
    "TOMADA": {"EN_PROCESO", "RECHAZADA"},
    "EN_PROCESO": {"PEND_CONFIRMACION", "VALIDADA", "RECHAZADA"},
    "PEND_CONFIRMACION": {"VALIDADA", "RECHAZADA"},
    "VALIDADA": set(),
    "RECHAZADA": set(),
}


def validar_transicion(
    estado_actual: str,
    nuevo_estado: str,
    tabla_transiciones: dict[str, set[str]],
    entidad: str,
) -> None:
    """Valida que la transición de estado esté permitida."""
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


# Máquina de estados ligera para MuestraLab (RN-03, RN-10)
TRANSICIONES_MUESTRA = {
    "PENDIENTE": {"TOMADA", "RECHAZADA"},
    "TOMADA": {"EN_PROCESO", "RECHAZADA"},
    "EN_PROCESO": {"PEND_CONFIRMACION", "VALIDADA", "RECHAZADA"},
    "PEND_CONFIRMACION": {"VALIDADA", "RECHAZADA"},
    "VALIDADA": set(),
    "RECHAZADA": set(),
}


def validar_transicion(
    estado_actual: str,
    nuevo_estado: str,
    tabla_transiciones: dict[str, set[str]],
    entidad: str,
) -> None:
    """Valida que la transición de estado esté permitida."""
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