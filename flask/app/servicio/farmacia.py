from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from app.servicio.excepciones import RecursoNoEncontradoError, ReglaNegocioError
from app.servicio.reglas_config import (
    DIAS_ALERTA_VENCIMIENTO,
    MAX_DIAS_RECETA_CONTROLADA,
    MAX_PORCENTAJE_AJUSTE,
    MIN_PORCENTAJE_AJUSTE,
    PORCENTAJE_AJUSTE_FARMACIA,
    RelojSistema,
)

DOS_DECIMALES = Decimal("0.01")


def _a_fecha(valor: date | datetime) -> date:
    return valor.date() if isinstance(valor, datetime) else valor


def validar_vigencia_receta(
    fecha_emision: date | datetime,
    es_controlado: bool,
    reloj=None,
) -> None:
    """RN-01: recetas controladas solo pueden dispensarse hasta 90 días desde su emisión."""
    if not es_controlado:
        return
    reloj = reloj or RelojSistema()
    dias = (reloj.hoy() - _a_fecha(fecha_emision)).days
    if dias > MAX_DIAS_RECETA_CONTROLADA:
        raise ReglaNegocioError(
            f"La receta de medicamento controlado excede la vigencia máxima de "
            f"{MAX_DIAS_RECETA_CONTROLADA} días ({dias} días transcurridos) (RN-01)."
        )


def calcular_precio_final(
    precio_unitario: Decimal | str | float,
    cantidad: int,
    porcentaje_ajuste: Decimal | None = None,
    descuento_manual: Decimal | None = None,
) -> tuple[Decimal, Decimal, Decimal]:
    """
    RN-11: aplica reducción uniforme parametrizable entre 10% y 20%, prohibiendo descuentos manuales.
    Retorna (precio_base_total, porcentaje_aplicado, precio_final).
    """
    if descuento_manual is not None and Decimal(str(descuento_manual)) != Decimal("0"):
        raise ReglaNegocioError(
            "No se permiten descuentos manuales o especiales; solo el ajuste uniforme parametrizado (RN-11)."
        )
    if cantidad <= 0:
        raise ReglaNegocioError("La cantidad debe ser mayor a cero.")

    porcentaje = (
        PORCENTAJE_AJUSTE_FARMACIA
        if porcentaje_ajuste is None
        else Decimal(str(porcentaje_ajuste))
    )
    if porcentaje < MIN_PORCENTAJE_AJUSTE or porcentaje > MAX_PORCENTAJE_AJUSTE:
        raise ReglaNegocioError(
            f"El porcentaje de ajuste debe estar entre {MIN_PORCENTAJE_AJUSTE * 100:.0f}% y "
            f"{MAX_PORCENTAJE_AJUSTE * 100:.0f}% (RN-11)."
        )

    precio_unit = Decimal(str(precio_unitario))
    precio_base = (precio_unit * Decimal(cantidad)).quantize(DOS_DECIMALES, rounding=ROUND_HALF_UP)
    precio_final = (precio_base * (Decimal("1") - porcentaje)).quantize(
        DOS_DECIMALES, rounding=ROUND_HALF_UP
    )
    return precio_base, porcentaje, precio_final


def clasificar_estado_lote(fecha_vencimiento: date, hoy: date) -> str:
    """RN-07: clasifica un lote en VENCIDO, PROXIMO_VENCER (<= 90 días) o VIGENTE."""
    dias_restantes = (fecha_vencimiento - hoy).days
    if dias_restantes <= 0:
        return "VENCIDO"
    if dias_restantes <= DIAS_ALERTA_VENCIMIENTO:
        return "PROXIMO_VENCER"
    return "VIGENTE"


def evaluar_lotes_vencimiento(lote_repo, reloj=None) -> dict:
    """RN-07: evalúa trimestralmente todos los lotes y separa VENCIDO / PROXIMO_VENCER del stock de venta."""
    reloj = reloj or RelojSistema()
    hoy = reloj.hoy()
    resumen = {"VIGENTE": 0, "PROXIMO_VENCER": 0, "VENCIDO": 0, "actualizados": 0}

    for lote in lote_repo.listar_todos():
        nuevo_estado = clasificar_estado_lote(lote.fecha_vencimiento, hoy)
        resumen[nuevo_estado] += 1
        if lote.estado != nuevo_estado:
            lote_repo.actualizar_estado(lote, nuevo_estado)
            resumen["actualizados"] += 1

    return resumen


def dispensar_medicamento(
    lote_repo,
    dispensacion_repo,
    lote_id,
    cantidad_solicitada: int,
    cantidad_entregada: int | None = None,
    orden_id=None,
    paciente_id=None,
    dispensado_por_id=None,
    es_controlado: bool = False,
    fecha_emision_receta: date | datetime | None = None,
    porcentaje_ajuste: Decimal | None = None,
    descuento_manual: Decimal | None = None,
    observaciones: str = "",
    reloj=None,
    notificador_clinica=None,
):
    """
    RN-01, RN-07, RN-11 y RN-12:
    Valida vigencia de receta controlada, lote vigente, stock disponible (entrega total o parcial),
    calcula precio con ajuste parametrizado, descuenta stock y notifica a Django si corresponde.
    """
    reloj = reloj or RelojSistema()
    lote = lote_repo.obtener_por_id(lote_id)
    if lote is None:
        raise RecursoNoEncontradoError("El lote de farmacia solicitado no existe.")

    estado_actual_lote = clasificar_estado_lote(lote.fecha_vencimiento, reloj.hoy())
    if lote.estado == "VENCIDO" or estado_actual_lote == "VENCIDO":
        raise ReglaNegocioError("No se puede dispensar un lote vencido (RN-07 / RN-12).")

    if es_controlado or lote.es_controlado:
        if fecha_emision_receta is None:
            raise ReglaNegocioError(
                "Los medicamentos controlados requieren fecha de emisión de receta vigente (RN-01)."
            )
        validar_vigencia_receta(fecha_emision_receta, True, reloj=reloj)

    if cantidad_solicitada <= 0:
        raise ReglaNegocioError("La cantidad solicitada debe ser mayor a cero.")

    entregar = cantidad_solicitada if cantidad_entregada is None else cantidad_entregada
    if entregar <= 0:
        raise ReglaNegocioError("La cantidad entregada debe ser mayor a cero (RN-12).")
    if entregar > cantidad_solicitada:
        raise ReglaNegocioError(
            "La cantidad entregada no puede superar la cantidad solicitada (RN-12)."
        )
    if entregar > lote.stock_actual:
        raise ReglaNegocioError(
            f"Stock insuficiente en el lote (disponible: {lote.stock_actual}, solicitado: {entregar}) (RN-12)."
        )

    precio_base, porcentaje, precio_final = calcular_precio_final(
        precio_unitario=lote.precio_unitario,
        cantidad=entregar,
        porcentaje_ajuste=porcentaje_ajuste,
        descuento_manual=descuento_manual,
    )

    estado_dispensacion = "PARCIAL" if entregar < cantidad_solicitada else "COMPLETA"
    lote_repo.descontar_stock(lote, entregar)

    dispensacion = dispensacion_repo.crear(
        orden_id=orden_id,
        paciente_id=paciente_id,
        lote_id=lote.id,
        cantidad=entregar,
        precio_base=precio_base,
        porcentaje_ajuste=porcentaje,
        precio_final=precio_final,
        estado=estado_dispensacion,
        dispensado_por_id=dispensado_por_id,
        observaciones=observaciones,
    )

    if orden_id is not None and notificador_clinica is not None:
        estado_orden = "PARCIAL" if estado_dispensacion == "PARCIAL" else "COMPLETADA"
        notificador_clinica.actualizar_estado_receta(
            receta_id=orden_id,
            nuevo_estado=estado_orden,
            motivo=f"Dispensación {estado_dispensacion} desde farmacia",
        )

    return dispensacion
