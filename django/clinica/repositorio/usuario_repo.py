from typing import Optional
from clinica.modelos import Paciente, Personal, Rol, Usuario


def obtener_rol_por_nombre(nombre: str) -> Optional[Rol]:
    """Busca un rol por su nombre exacto (en mayúsculas)."""
    return Rol.objects.filter(nombre=nombre.upper()).first()


def buscar_usuario_por_sub(auth0_sub: str) -> Optional[Usuario]:
    """Busca un usuario por su identificador único de Auth0."""
    return Usuario.objects.select_related("rol").filter(auth0_sub=auth0_sub).first()


def buscar_usuario_por_email(email: str) -> Optional[Usuario]:
    """Busca un usuario por su correo electrónico (insensible a mayúsculas)."""
    return Usuario.objects.select_related("rol").filter(email__iexact=email).first()


def actualizar_auth0_sub(usuario: Usuario, auth0_sub: str) -> Usuario:
    """Actualiza el auth0_sub de un usuario existente para unificar proveedores de login."""
    usuario.auth0_sub = auth0_sub
    usuario.save(update_fields=["auth0_sub", "actualizado_en"])
    return usuario


def crear_usuario(auth0_sub: str, email: str, nombre_completo: str, rol: Rol) -> Usuario:
    """Crea un nuevo registro en clinica.usuarios."""
    return Usuario.objects.create(
        auth0_sub=auth0_sub,
        email=email.lower().strip(),
        nombre_completo=nombre_completo.strip() or email.lower().strip(),
        rol=rol,
    )


def asegurar_perfil_paciente(usuario: Usuario) -> Paciente:
    """Garantiza de forma idempotente que un usuario con rol PACIENTE tenga perfil en clinica.pacientes."""
    partes = usuario.nombre_completo.strip().split(maxsplit=1)
    nombres = partes[0] if partes else usuario.email
    apellidos = partes[1] if len(partes) > 1 else ""

    paciente, _ = Paciente.objects.get_or_create(
        usuario=usuario,
        defaults={
            "nombres": nombres,
            "apellidos": apellidos,
        },
    )
    return paciente


AREAS_POR_ROL = {
    "MEDICO": ("Consulta Externa", "Medicina General"),
    "ENFERMERIA": ("Triaje y Procedimientos", "Enfermería Clínica"),
    "LABORATORIO": ("Laboratorio Clínico", "Bioquímica Clínica"),
    "FARMACIA": ("Farmacia Central", "Química Farmacéutica"),
    "ADMIN": ("Administración", "Gestión Clínica"),
}


def asegurar_perfil_personal(usuario: Usuario) -> Personal:
    """Garantiza de forma idempotente que un usuario de staff tenga perfil en clinica.personal."""
    area, especialidad = AREAS_POR_ROL.get(usuario.rol.nombre, ("Clínica", ""))
    personal, _ = Personal.objects.get_or_create(
        usuario=usuario,
        defaults={
            "area": area,
            "especialidad": especialidad,
        },
    )
    return personal
