import uuid
from django.db import models
from clinica.modelos.usuario import Usuario


class AuditoriaEvento(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    usuario = models.ForeignKey(
        Usuario,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="eventos_auditoria",
    )
    entidad = models.CharField(max_length=100)
    entidad_id = models.UUIDField(null=True, blank=True)
    accion = models.CharField(max_length=50)
    motivo = models.TextField(blank=True, default="")
    detalle_json = models.JSONField(default=dict, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "auditoria_eventos"
        ordering = ["-creado_en"]
        indexes = [
            models.Index(
                fields=["entidad", "entidad_id"],
                name="idx_auditoria_entidad",
            ),
            models.Index(fields=["creado_en"], name="idx_auditoria_creado_en"),
        ]

    def __str__(self):
        return f"[{self.accion}] {self.entidad} ({self.entidad_id})"
