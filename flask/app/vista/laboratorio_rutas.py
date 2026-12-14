from flask import Blueprint, jsonify, request

from app.auth.auth0_jwt import requires_role
from app.repositorio.operaciones_repo import MuestraRepo
from app.repositorio.paginacion import leer_parametros_paginacion
from app.servicio import laboratorio
from app.servicio.excepciones import RecursoNoEncontradoError
from app.servicio.notificador_clinica import NotificadorClinicaHTTP
from app.vista.helpers import manejar_errores_dominio, obtener_rol_jwt

laboratorio_bp = Blueprint("laboratorio", __name__, url_prefix="/api/laboratorio")
muestra_repo = MuestraRepo()


def _serializar_muestra(m) -> dict:
    return {
        "id": str(m.id),
        "orden_id": str(m.orden_id),
        "paciente_id": str(m.paciente_id) if m.paciente_id else None,
        "tipo_muestra": m.tipo_muestra,
        "es_emergencia": m.es_emergencia,
        "es_prueba_sensible": m.es_prueba_sensible,
        "condiciones_cumplidas": m.condiciones_cumplidas,
        "estado": m.estado,
        "resultado": m.resultado,
        "confirmado_por_medico_id": (
            str(m.confirmado_por_medico_id) if m.confirmado_por_medico_id else None
        ),
        "recibida_en": m.recibida_en.isoformat(),
    }


@laboratorio_bp.get("/muestras")
@requires_role("LABORATORIO", "MEDICO", "ADMIN", "PACIENTE")
@manejar_errores_dominio
def listar_muestras():
    rol = obtener_rol_jwt()
    page, page_size, ordering = leer_parametros_paginacion(request.args)
    res = muestra_repo.listar(
        page=page,
        page_size=page_size,
        ordering=ordering,
        estado=request.args.get("estado"),
        paciente_id=request.args.get("paciente_id"),
        search=(request.args.get("search") or "").strip(),
        solo_visibles_paciente=(rol == "PACIENTE"),
    )
    res["items"] = [_serializar_muestra(m) for m in res["items"]]
    return jsonify(res), 200


@laboratorio_bp.get("/muestras/<uuid:muestra_id>")
@requires_role("LABORATORIO", "MEDICO", "ADMIN", "PACIENTE")
@manejar_errores_dominio
def detalle_muestra(muestra_id):
    muestra = muestra_repo.obtener_por_id(muestra_id)
    if muestra is None:
        raise RecursoNoEncontradoError("La muestra solicitada no existe.")
    laboratorio.verificar_visibilidad_muestra(muestra, obtener_rol_jwt())
    return jsonify(_serializar_muestra(muestra)), 200


@laboratorio_bp.post("/muestras")
@requires_role("LABORATORIO")
@manejar_errores_dominio
def crear_muestra():
    datos = request.get_json(silent=True) or {}
    muestra = laboratorio.recepcionar_muestra(
        muestra_repo=muestra_repo,
        orden_id=datos.get("orden_id"),
        tipo_muestra=datos.get("tipo_muestra", ""),
        orden_firmada=bool(datos.get("orden_firmada", False)),
        paciente_id=datos.get("paciente_id"),
        es_emergencia=bool(datos.get("es_emergencia", False)),
        es_prueba_sensible=bool(datos.get("es_prueba_sensible", False)),
        condiciones_cumplidas=bool(datos.get("condiciones_cumplidas", True)),
    )
    return jsonify(_serializar_muestra(muestra)), 201


@laboratorio_bp.patch("/muestras/<uuid:muestra_id>")
@requires_role("LABORATORIO", "MEDICO")
@manejar_errores_dominio
def actualizar_muestra(muestra_id):
    datos = request.get_json(silent=True) or {}
    nuevo_estado = (datos.get("estado") or "").upper().strip()
    actualizada = laboratorio.actualizar_estado_muestra(
        muestra_repo=muestra_repo,
        muestra_id=muestra_id,
        nuevo_estado=nuevo_estado,
        resultado=datos.get("resultado"),
        confirmado_por_medico_id=datos.get("confirmado_por_medico_id"),
    )
    if actualizada.estado == "VALIDADA" and actualizada.orden_id:
        NotificadorClinicaHTTP().actualizar_estado_receta(
            receta_id=actualizada.orden_id,
            nuevo_estado="COMPLETADA",
            motivo="Muestra de laboratorio validada",
        )
    return jsonify(_serializar_muestra(actualizada)), 200
