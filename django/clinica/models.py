"""Re-exporta los modelos de la capa modelos/ para descubrimiento automático de Django."""

from clinica.modelos import (
    AuditoriaEvento,
    AusenciaPersonal,
    CitaConsulta,
    Paciente,
    Personal,
    RecetaOrden,
    Rol,
    Usuario,
)

__all__ = [
    "Rol",
    "Usuario",
    "Paciente",
    "Personal",
    "AusenciaPersonal",
    "CitaConsulta",
    "RecetaOrden",
    "AuditoriaEvento",
]
