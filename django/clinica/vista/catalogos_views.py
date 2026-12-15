from django.db.models import Q
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from clinica.auth.auth0_jwt import requires_role
from clinica.modelos import Paciente, Personal
from clinica.vista.helpers import manejar_errores_dominio


@api_view(["GET"])
@requires_role("ADMIN", "MEDICO", "ENFERMERIA", "LABORATORIO", "FARMACIA")
@manejar_errores_dominio
def catalogo_pacientes(request):
    """Devuelve lista liviana de pacientes (máx. 50) para selectores legibles en el frontend."""
    search = (request.query_params.get("search") or "").strip()
    qs = Paciente.objects.filter(activo=True)
    if search:
        qs = qs.filter(
            Q(nombres__icontains=search)
            | Q(apellidos__icontains=search)
            | Q(documento_identidad__icontains=search)
        )
    items = [
        {
            "id": str(p.id),
            "nombre": f"{p.nombres} {p.apellidos}".strip(),
            "documento_identidad": p.documento_identidad or "Sin CI",
        }
        for p in qs.order_by("apellidos", "nombres")[:50]
    ]
    return Response({"items": items}, status=status.HTTP_200_OK)


@api_view(["GET"])
@requires_role("ADMIN", "MEDICO", "ENFERMERIA", "LABORATORIO", "FARMACIA")
@manejar_errores_dominio
def catalogo_personal(request):
    """Devuelve lista liviana del personal activo para selectores de médico/suplente."""
    search = (request.query_params.get("search") or "").strip()
    rol = (request.query_params.get("rol") or "").strip().upper()
    qs = Personal.objects.select_related("usuario", "usuario__rol").filter(activo=True)
    if rol:
        qs = qs.filter(usuario__rol__nombre=rol)
    if search:
        qs = qs.filter(
            Q(usuario__nombre_completo__icontains=search)
            | Q(especialidad__icontains=search)
            | Q(area__icontains=search)
        )
    items = [
        {
            "id": str(p.id),
            "nombre": p.usuario.nombre_completo,
            "rol": p.usuario.rol.nombre,
            "especialidad": p.especialidad,
            "area": p.area,
        }
        for p in qs.order_by("usuario__nombre_completo")[:100]
    ]
    return Response({"items": items}, status=status.HTTP_200_OK)
