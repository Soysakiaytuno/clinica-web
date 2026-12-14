from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from clinica.auth.auth0_jwt import ROLE_CLAIM, ROLES_VALIDOS, requires_role  
from clinica.servicio.auth_service import RolNoConfiguradoError, UsuarioInactivoError, sincronizar_usuario_auth0

@api_view(["GET"])
@requires_role(*ROLES_VALIDOS)
def validar_usuario(request):
    payload = request.jwt_payload
    sub = payload.get("sub", "")
    email = payload.get("https://clinica-web/email") or payload.get("email", "")
    nombre = payload.get("https://clinica-web/nombre") or payload.get("name")
    rol_nombre = payload.get(ROLE_CLAIM) or payload.get("rol", "PACIENTE")
    try:
        usuario = sincronizar_usuario_auth0(sub=sub, email=email, nombre=nombre, rol_nombre=rol_nombre)
        return Response(
            {
                "id": str(usuario.id),
                "email": usuario.email,
                "nombre_completo": usuario.nombre_completo,
                "rol": usuario.rol.nombre,
                "activo": usuario.activo,
            },
            status=status.HTTP_200_OK,
        )
    except RolNoConfiguradoError as exc:
        return Response(
            {"error": "Configuracion incompleta", "mensaje": str(exc)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    except UsuarioInactivoError as exc:
        return Response(
            {"error": "Usuario inactivo", "mensaje": str(exc)}, status=status.HTTP_403_FORBIDDEN
        )