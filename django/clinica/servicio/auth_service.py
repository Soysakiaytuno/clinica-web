from django.db import transaction
from clinica.modelos import Usuario
from clinica.repositorio import usuario_repo


class UsuarioInactivoError(Exception):
    """Error de dominio lanzado cuando un usuario existe pero está desactivado."""


class RolNoConfiguradoError(Exception):
    """Error de dominio lanzado si los roles base aún no fueron sembrados con seed_roles."""


@transaction.atomic
def sincronizar_usuario_auth0(
    sub: str,
    email: str,
    nombre: str,
    rol_nombre: str,
) -> Usuario:
    """
    Sincroniza la identidad de Auth0 con clinica.usuarios:
    1. Busca por auth0_sub.
    2. Si no existe, busca por email y unifica el auth0_sub (Local / Google / GitHub).
    3. Si tampoco existe, crea el usuario con el rol indicado (por defecto PACIENTE)
       y asegura su perfil en clinica.pacientes si corresponde.
    4. Bloquea el acceso con UsuarioInactivoError si usuario.activo es False.
    """
    usuario = usuario_repo.buscar_usuario_por_sub(sub)

    if usuario is None and email:
        usuario = usuario_repo.buscar_usuario_por_email(email)
        if usuario is not None:
            usuario = usuario_repo.actualizar_auth0_sub(usuario, sub)

    if usuario is None:
        rol_objetivo = (rol_nombre or "PACIENTE").upper()
        rol = usuario_repo.obtener_rol_por_nombre(rol_objetivo)
        if rol is None:
            rol = usuario_repo.obtener_rol_por_nombre("PACIENTE")
        if rol is None:
            raise RolNoConfiguradoError(
                "No existen roles base en clinica.roles. Ejecuta 'python manage.py seed_roles'."
            )

        email_final = (email or f"{sub}@sin-correo.local").lower().strip()
        usuario = usuario_repo.crear_usuario(
            auth0_sub=sub,
            email=email_final,
            nombre_completo=nombre or email_final,
            rol=rol,
        )

    if usuario.rol.nombre == "PACIENTE":
        usuario_repo.asegurar_perfil_paciente(usuario)
    else:
        usuario_repo.asegurar_perfil_personal(usuario)

    if not usuario.activo:
        raise UsuarioInactivoError("La cuenta de usuario se encuentra inactiva.")

    return usuario
