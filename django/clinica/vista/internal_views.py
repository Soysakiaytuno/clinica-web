from django.db import transaction
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from clinica.auth.internal_auth import requires_internal_key
from clinica.repositorio.clinica_repo import AuditoriaRepo, OrdenRepo
from clinica.servicio import auditoria_service
from clinica.servicio.excepciones import RecursoNoEncontradoError
from clinica.servicio.reglas_config import TRANSICIONES_RECETA, validar_transicion
from clinica.vista.helpers import manejar_errores_dominio

orden_repo = OrdenRepo()
auditoria_repo = AuditoriaRepo()


@api_view(["PATCH"])
@requires_internal_key
@manejar_errores_dominio
def actualizar_estado_receta_interno(request, receta_id):
    """Sincronización interna Flask -> Django: actualiza RecetaOrden.estado y registra auditoría."""
    datos = request.data or {}
    nuevo_estado = (datos.get("estado") or "").upper().strip()
    motivo = (datos.get("motivo") or "Actualización desde servicio de operaciones").strip()

    orden = orden_repo.obtener_por_id(receta_id)
    if orden is None:
        raise RecursoNoEncontradoError("La receta/orden indicada no existe.")

    estado_anterior = orden.estado
    if nuevo_estado != estado_anterior:
        validar_transicion(estado_anterior, nuevo_estado, TRANSICIONES_RECETA, "RecetaOrden")

    with transaction.atomic():
        actualizada = orden_repo.actualizar(orden, estado=nuevo_estado)
        auditoria_service.registrar_evento(
            auditoria_repo=auditoria_repo,
            usuario_id=None,
            entidad="RecetaOrden",
            entidad_id=actualizada.id,
            accion="ACTUALIZAR_ESTADO",
            motivo=motivo,
            detalle_json={
                "estado_anterior": estado_anterior,
                "estado_nuevo": nuevo_estado,
            },
        )

    return Response(
        {
            "id": str(actualizada.id),
            "estado_anterior": estado_anterior,
            "estado": actualizada.estado,
        },
        status=status.HTTP_200_OK,
    )
