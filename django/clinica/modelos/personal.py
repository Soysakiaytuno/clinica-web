import uuid
from django.db import models
from clinica.modelos.usuario import Usuario


class Personal(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    usuario = models.OneToOneField(
        Usuario,
        on_delete=models.PROTECT,
        related_name="perfil_personal",
    )
    matricula_profesional = models.CharField(
        max_length=80,
        unique=True,
        null=True,
        blank=True,
    )
    especialidad = models.CharField(max_length=100, blank=True, default="")
    area = models.CharField(max_length=50)
    telefono = models.CharField(max_length=30, blank=True, default="")
    activo = models.BooleanField(default=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "personal"
        ordering = ["area", "especialidad"]
        indexes = [
            models.Index(fields=["area", "activo"], name="idx_personal_area_activo"),
        ]

    def __str__(self):
        return f"{self.usuario.nombre_completo} - {self.area}"
