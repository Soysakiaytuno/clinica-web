import uuid
from django.db import models
from clinica.modelos.paciente import Paciente
from clinica.modelos.personal import Personal


class CitaConsulta(models.Model):
    class Tipo(models.TextChoices):
        NORMAL = "NORMAL", "Normal"
        RECONSULTA = "RECONSULTA", "Reconsulta"
        EMERGENCIA = "EMERGENCIA", "Emergencia"

    class Estado(models.TextChoices):
        PROGRAMADA = "PROGRAMADA", "Programada"
        EN_CURSO = "EN_CURSO", "En curso"
        COMPLETADA = "COMPLETADA", "Completada"
        NO_ASISTIO = "NO_ASISTIO", "No asistió"
        REPROGRAMADA = "REPROGRAMADA", "Reprogramada"
        CANCELADA = "CANCELADA", "Cancelada"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    paciente = models.ForeignKey(
        Paciente,
        on_delete=models.PROTECT,
        related_name="citas_consultas",
    )
    medico = models.ForeignKey(
        Personal,
        on_delete=models.PROTECT,
        related_name="citas_atendidas",
    )
    consulta_origen = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reconsultas",
    )
    tipo = models.CharField(
        max_length=20,
        choices=Tipo.choices,
        default=Tipo.NORMAL,
    )
    estado = models.CharField(
        max_length=30,
        choices=Estado.choices,
        default=Estado.PROGRAMADA,
    )
    fecha_hora_programada = models.DateTimeField()
    fecha_hora_atencion = models.DateTimeField(null=True, blank=True)
    motivo_consulta = models.TextField(blank=True, default="")
    diagnostico = models.TextField(blank=True, default="")
    observaciones = models.TextField(blank=True, default="")
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "citas_consultas"
        ordering = ["-fecha_hora_programada"]
        indexes = [
            models.Index(
                fields=["paciente", "fecha_hora_programada"],
                name="idx_cita_paciente_fecha",
            ),
            models.Index(
                fields=["medico", "fecha_hora_programada"],
                name="idx_cita_medico_fecha",
            ),
            models.Index(fields=["estado"], name="idx_cita_estado"),
        ]

    def __str__(self):
        return f"Consulta {self.tipo} - {self.paciente} ({self.estado})"
