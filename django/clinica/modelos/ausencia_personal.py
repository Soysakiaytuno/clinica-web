import uuid
from django.db import models
from clinica.modelos.personal import Personal


class AusenciaPersonal(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "PENDIENTE", "Pendiente"
        APROBADA = "APROBADA", "Aprobada"
        RECHAZADA = "RECHAZADA", "Rechazada"
        CANCELADA = "CANCELADA", "Cancelada"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    personal = models.ForeignKey(
        Personal,
        on_delete=models.PROTECT,
        related_name="ausencias",
    )
    suplente = models.ForeignKey(
        Personal,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="suplencias",
    )
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    motivo = models.TextField()
    estado = models.CharField(
        max_length=30,
        choices=Estado.choices,
        default=Estado.PENDIENTE,
    )
    solicitado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "ausencias_personal"
        ordering = ["-fecha_inicio"]
        indexes = [
            models.Index(
                fields=["personal", "fecha_inicio", "fecha_fin"],
                name="idx_ausencia_personal_fechas",
            ),
            models.Index(fields=["estado"], name="idx_ausencia_estado"),
        ]

    def __str__(self):
        return f"{self.personal} ({self.fecha_inicio} -> {self.fecha_fin})"
