import uuid
from django.db import models
from clinica.modelos.usuario import Usuario


class Paciente(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    usuario = models.OneToOneField(
        Usuario,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="perfil_paciente",
    )
    documento_identidad = models.CharField(
        max_length=50,
        unique=True,
        null=True,
        blank=True,
    )
    nombres = models.CharField(max_length=100)
    apellidos = models.CharField(max_length=100, blank=True, default="")
    fecha_nacimiento = models.DateField(null=True, blank=True)
    telefono = models.CharField(max_length=30, blank=True, default="")
    direccion = models.TextField(blank=True, default="")
    grupo_sanguineo = models.CharField(max_length=10, blank=True, default="")
    alergias = models.TextField(blank=True, default="")
    activo = models.BooleanField(default=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "pacientes"
        ordering = ["apellidos", "nombres"]
        indexes = [
            models.Index(fields=["apellidos", "nombres"], name="idx_paciente_nombre"),
        ]

    def __str__(self):
        return f"{self.apellidos}, {self.nombres} ({self.documento_identidad})"
