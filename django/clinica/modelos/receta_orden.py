import uuid
from django.db import models
from clinica.modelos.cita_consulta import CitaConsulta
from clinica.modelos.paciente import Paciente
from clinica.modelos.personal import Personal


class RecetaOrden(models.Model):
    class Tipo(models.TextChoices):
        RECETA = "RECETA", "Receta médica"
        LABORATORIO = "LABORATORIO", "Orden de laboratorio"
        ENFERMERIA = "ENFERMERIA", "Orden de enfermería"

    class Estado(models.TextChoices):
        EMITIDA = "EMITIDA", "Emitida"
        PARCIAL = "PARCIAL", "Parcial"
        COMPLETADA = "COMPLETADA", "Completada"
        ANULADA = "ANULADA", "Anulada"
        VENCIDA = "VENCIDA", "Vencida"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    consulta = models.ForeignKey(
        CitaConsulta,
        on_delete=models.PROTECT,
        related_name="recetas_ordenes",
    )
    paciente = models.ForeignKey(
        Paciente,
        on_delete=models.PROTECT,
        related_name="recetas_ordenes",
    )
    medico = models.ForeignKey(
        Personal,
        on_delete=models.PROTECT,
        related_name="recetas_emitidas",
    )
    tipo = models.CharField(max_length=20, choices=Tipo.choices)
    es_controlado = models.BooleanField(default=False)
    firmada = models.BooleanField(default=False)
    estado = models.CharField(
        max_length=30,
        choices=Estado.choices,
        default=Estado.EMITIDA,
    )
    descripcion = models.TextField()
    indicaciones = models.TextField(blank=True, default="")
    fecha_emision = models.DateTimeField(auto_now_add=True)
    fecha_vencimiento = models.DateField(null=True, blank=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "recetas_ordenes"
        ordering = ["-fecha_emision"]
        indexes = [
            models.Index(
                fields=["paciente", "tipo", "estado"],
                name="idx_receta_paciente_tipo_est",
            ),
            models.Index(fields=["fecha_emision"], name="idx_receta_fecha_emision"),
        ]

    def __str__(self):
        return f"{self.tipo} - {self.paciente} ({self.estado})"
