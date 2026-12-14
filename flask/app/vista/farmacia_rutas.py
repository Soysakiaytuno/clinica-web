from decimal import Decimal
from flask import Blueprint, g, jsonify, request

from app.auth.auth0_jwt import requires_role
from app.repositorio.operaciones_repo import DispensacionRepo, LoteRepo
from app.repositorio.paginacion import leer_parametros_paginacion
from app.servicio import farmacia
from app.servicio.notificador_clinica import NotificadorClinicaHTTP
from app.vista.helpers import manejar_errores_dominio, parsear_fecha

farmacia_bp = Blueprint("farmacia", __name__, url_prefix="/api/farmacia")
lote_repo = LoteRepo()
dispensacion_repo = DispensacionRepo()


def _serializar_lote(l) -> dict:
    return {
        "id": str(l.id),
        "codigo_lote": l.codigo_lote,
        "medicamento_nombre": l.medicamento_nombre,
        "es_controlado": l.es_controlado,
        "es_venta_libre": l.es_venta_libre,
        "stock_actual": l.stock_actual,
        "precio_unitario": str(l.precio_unitario),
        "fecha_vencimiento": l.fecha_vencimiento.isoformat(),
        "estado": l.estado,
    }


def _serializar_dispensacion(d) -> dict:
    return {
        "id": str(d.id),
        "orden_id": str(d.orden_id) if d.orden_id else None,
        "paciente_id": str(d.paciente_id) if d.paciente_id else None,
        "lote_id": str(d.lote_id),
        "cantidad": d.cantidad,
        "precio_base": str(d.precio_base),
        "porcentaje_ajuste": str(d.porcentaje_ajuste),
        "precio_final": str(d.precio_final),
        "estado": d.estado,
        "observaciones": d.observaciones,
        "dispensado_en": d.dispensado_en.isoformat(),
    }


@farmacia_bp.post("/validar-simulacion")
@requires_role("FARMACIA")
@manejar_errores_dominio
def validar_simulacion():
    datos = request.get_json(silent=True) or {}
    fecha_emision = parsear_fecha(datos.get("fecha_emision"), "fecha_emision")
    es_controlado = bool(datos.get("es_controlado", False))
    farmacia.validar_vigencia_receta(fecha_emision, es_controlado)
    precio_base, porcentaje, precio_final = farmacia.calcular_precio_final(
        precio_unitario=datos.get("precio_base", "0"),
        cantidad=int(datos.get("cantidad", 1)),
        descuento_manual=datos.get("descuento_manual"),
    )
    return jsonify({
        "status": "ok",
        "usuario_sub": g.jwt_payload.get("sub", ""),
        "precio_base": str(precio_base),
        "porcentaje_ajuste": str(porcentaje),
        "precio_final": str(precio_final),
    }), 200


@farmacia_bp.get("/lotes")
@requires_role("FARMACIA", "ADMIN")
@manejar_errores_dominio
def listar_lotes():
    page, page_size, ordering = leer_parametros_paginacion(request.args)
    ctrl_raw = request.args.get("es_controlado")
    es_controlado = None
    if ctrl_raw in ("true", "1"):
        es_controlado = True
    elif ctrl_raw in ("false", "0"):
        es_controlado = False

    res = lote_repo.listar(
        page=page,
        page_size=page_size,
        ordering=ordering,
        estado=request.args.get("estado"),
        search=(request.args.get("search") or "").strip(),
        es_controlado=es_controlado,
    )
    res["items"] = [_serializar_lote(l) for l in res["items"]]
    return jsonify(res), 200


@farmacia_bp.post("/lotes")
@requires_role("FARMACIA", "ADMIN")
@manejar_errores_dominio
def crear_lote():
    datos = request.get_json(silent=True) or {}
    lote = lote_repo.crear(
        codigo_lote=datos["codigo_lote"],
        medicamento_nombre=datos["medicamento_nombre"],
        es_controlado=bool(datos.get("es_controlado", False)),
        es_venta_libre=bool(datos.get("es_venta_libre", False)),
        stock_actual=int(datos.get("stock_actual", 0)),
        precio_unitario=Decimal(str(datos["precio_unitario"])),
        fecha_vencimiento=parsear_fecha(datos.get("fecha_vencimiento"), "fecha_vencimiento"),
        estado="VIGENTE",
    )
    return jsonify(_serializar_lote(lote)), 201


@farmacia_bp.post("/lotes/evaluar-vencimiento")
@requires_role("FARMACIA", "ADMIN")
@manejar_errores_dominio
def evaluar_vencimiento():
    resumen = farmacia.evaluar_lotes_vencimiento(lote_repo)
    return jsonify(resumen), 200


@farmacia_bp.get("/dispensaciones")
@requires_role("FARMACIA", "ADMIN")
@manejar_errores_dominio
def listar_dispensaciones():
    page, page_size, ordering = leer_parametros_paginacion(request.args)
    res = dispensacion_repo.listar(
        page=page,
        page_size=page_size,
        ordering=ordering,
        estado=request.args.get("estado"),
        orden_id=request.args.get("orden_id"),
        paciente_id=request.args.get("paciente_id"),
    )
    res["items"] = [_serializar_dispensacion(d) for d in res["items"]]
    return jsonify(res), 200


@farmacia_bp.post("/dispensaciones")
@requires_role("FARMACIA")
@manejar_errores_dominio
def crear_dispensacion():
    datos = request.get_json(silent=True) or {}
    fecha_receta = (
        parsear_fecha(datos.get("fecha_emision_receta"), "fecha_emision_receta")
        if datos.get("fecha_emision_receta")
        else None
    )
    disp = farmacia.dispensar_medicamento(
        lote_repo=lote_repo,
        dispensacion_repo=dispensacion_repo,
        lote_id=datos["lote_id"],
        cantidad_solicitada=int(datos.get("cantidad_solicitada", datos.get("cantidad", 0))),
        cantidad_entregada=(
            int(datos["cantidad_entregada"]) if datos.get("cantidad_entregada") is not None else None
        ),
        orden_id=datos.get("orden_id"),
        paciente_id=datos.get("paciente_id"),
        dispensado_por_id=datos.get("dispensado_por_id"),
        es_controlado=bool(datos.get("es_controlado", False)),
        fecha_emision_receta=fecha_receta,
        porcentaje_ajuste=datos.get("porcentaje_ajuste"),
        descuento_manual=datos.get("descuento_manual"),
        observaciones=datos.get("observaciones", ""),
        notificador_clinica=NotificadorClinicaHTTP(),
    )
    return jsonify(_serializar_dispensacion(disp)), 201
