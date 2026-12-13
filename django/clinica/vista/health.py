from django.db import connection
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response


@api_view(["GET"])
def health_check(request):
    """Valida que el servicio Django y la conexión a PostgreSQL (esquema clinica) estén activos."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1, current_schema();")
            row = cursor.fetchone()
        return Response(
            {
                "status": "ok",
                "service": "django",
                "database": "connected",
                "schema": row[1] if row else "clinica",
            },
            status=status.HTTP_200_OK,
        )
    except Exception as exc:
        return Response(
            {
                "status": "error",
                "service": "django",
                "database": "disconnected",
                "detail": str(exc),
            },
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
