from flask import Blueprint, jsonify, request

from app.auth.auth0_jwt import requires_role
from app.repositorio.operaciones_repo import ProcedimientoRepo
from app.repositorio.paginacion import leer_parametros_paginacion
from app.servicio import enfermeria
from app.vista.helpers import manejar_errores_dominio

enfermeria_bp = Blueprint("enfermeria", __name__, url_prefix="/api/enfermeria")
proc_repo = ProcedimientoRepo()


def _serializar_procedimiento(p) -> dict:
    return {
        "id": str(p.id),
        "orden_id": str(p.orden_id) if p.orden_id else None,
        "paciente_id": str(p.paciente_id),
        "enfermero_id": str(p.enfermero_id) if p.enfermero_id else None,
        "tipo_procedimiento": p.tipo_procedimiento,
        "prioridad_triaje": p.prioridad_triaje,
        "signos_vitales_json": p.signos_vitales_json,
        "observaciones": p.observaciones,
        "estado": p.estado,
        "realizado_en": p.realizado_en.isoformat(),
    }


@enfermeria_bp.get("/procedimientos")
@requires_role("ENFERMERIA", "MEDICO", "ADMIN")
@manejar_errores_dominio
def listar_procedimientos():
    page, page_size, ordering = leer_parametros_paginacion(request.args)
    res = proc_repo.listar(
        page=page,
        page_size=page_size,
        ordering=ordering,
        paciente_id=request.args.get("paciente_id"),
        prioridad_triaje=request.args.get("prioridad_triaje"),
        estado=request.args.get("estado"),
        search=(request.args.get("search") or "").strip(),
    )
    res["items"] = [_serializar_procedimiento(p) for p in res["items"]]
    return jsonify(res), 200


@enfermeria_bp.post("/procedimientos")
@requires_role("ENFERMERIA")
@manejar_errores_dominio
def crear_procedimiento():
    datos = request.get_json(silent=True) or {}
    proc = enfermeria.registrar_procedimiento(
        procedimiento_repo=proc_repo,
        paciente_id=datos["paciente_id"],
        tipo_procedimiento=datos.get("tipo_procedimiento", ""),
        requiere_medicacion=bool(datos.get("requiere_medicacion", False)),
        orden_id=datos.get("orden_id"),
        orden_firmada=bool(datos.get("orden_firmada", False)),
        enfermero_id=datos.get("enfermero_id"),
        prioridad_triaje=datos.get("prioridad_triaje"),
        signos_vitales_json=datos.get("signos_vitales_json"),
        observaciones=datos.get("observaciones", ""),
    )
    return jsonify(_serializar_procedimiento(proc)), 201


@enfermeria_bp.patch("/procedimientos/<uuid:proc_id>/anular")
@requires_role("ENFERMERIA", "ADMIN")
@manejar_errores_dominio
def anular_procedimiento(proc_id):
    datos = request.get_json(silent=True) or {}
    anulado = enfermeria.anular_procedimiento(
        procedimiento_repo=proc_repo,
        procedimiento_id=proc_id,
        motivo=datos.get("motivo", ""),
    )
    return jsonify(_serializar_procedimiento(anulado)), 200


@enfermeria_bp.delete("/procedimientos/<uuid:proc_id>")
@requires_role("ENFERMERIA", "ADMIN")
@manejar_errores_dominio
def eliminar_procedimiento(proc_id):
    enfermeria.bloquear_borrado_fisico()
