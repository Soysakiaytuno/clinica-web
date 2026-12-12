import uuid
from django.db import models
from clinica.modelos.rol import Rol


class Usuario(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    auth0_sub = models.CharField(max_length=255, unique=True)
    email = models.EmailField(unique=True)
    nombre_completo = models.CharField(max_length=150)
    rol = models.ForeignKey(Rol, on_delete=models.PROTECT, related_name="usuarios")
    activo = models.BooleanField(default=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "usuarios"
        ordering = ["-creado_en"]
        indexes = [
            models.Index(fields=["rol", "activo"], name="idx_usuario_rol_activo"),
        ]

    def __str__(self):
        return f"{self.email} ({self.rol.nombre})"
