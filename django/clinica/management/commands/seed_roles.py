from django.core.management.base import BaseCommand
from clinica.modelos import Rol

ROLES_BASE = [
    ("ADMIN", "Administrador general del sistema"),
    ("MEDICO", "Médico de consulta externa y seguimiento"),
    ("ENFERMERIA", "Personal de enfermería y triaje"),
    ("LABORATORIO", "Personal de laboratorio clínico"),
    ("FARMACIA", "Personal de farmacia e inventario"),
    ("PACIENTE", "Paciente con acceso al portal personal"),
]


class Command(BaseCommand):
    help = "Inserta de forma idempotente los 6 roles base en clinica.roles."

    def handle(self, *args, **options):
        creados = 0
        for nombre, descripcion in ROLES_BASE:
            _, creado = Rol.objects.get_or_create(
                nombre=nombre,
                defaults={"descripcion": descripcion},
            )
            if creado:
                creados += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Seed de roles completado: {creados} nuevos, {len(ROLES_BASE)} roles base verificados."
            )
        )
