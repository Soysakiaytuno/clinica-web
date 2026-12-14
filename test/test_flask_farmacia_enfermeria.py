from datetime import date, datetime, timezone
from decimal import Decimal
import uuid
import pytest

from app.servicio import enfermeria, farmacia
from app.servicio.excepciones import ReglaNegocioError
from app.servicio.reglas_config import RelojFijo
from fakes import (
    FakeDispensacionRepo,
    FakeLote,
    FakeLoteRepo,
    FakeNotificadorClinica,
    FakeProcedimientoRepo,
)


# --- RN-01: Vigencia de recetas controladas (máximo 90 días) ---

def test_rn01_receta_controlada_en_limite_90_dias_es_valida():
    reloj = RelojFijo(datetime(2026, 7, 30, 10, 0, tzinfo=timezone.utc))
    # 2026-05-01 -> 2026-07-30 son exactamente 90 días
    farmacia.validar_vigencia_receta(date(2026, 5, 1), es_controlado=True, reloj=reloj)


def test_rn01_receta_controlada_vencida_91_dias_falla_422():
    reloj = RelojFijo(datetime(2026, 7, 31, 10, 0, tzinfo=timezone.utc))
    with pytest.raises(ReglaNegocioError):
        farmacia.validar_vigencia_receta(date(2026, 5, 1), es_controlado=True, reloj=reloj)


# --- RN-07: Evaluación trimestral de lotes (90 días) ---

def test_rn07_evaluacion_lotes_clasifica_vencido_proximo_y_vigente():
    reloj = RelojFijo(datetime(2026, 5, 1, 9, 0, tzinfo=timezone.utc))
    lote_vencido = FakeLote(
        id=uuid.uuid4(),
        codigo_lote="LOT-V",
        medicamento_nombre="Ibuprofeno",
        stock_actual=10,
        precio_unitario=Decimal("5.00"),
        fecha_vencimiento=date(2026, 5, 1),
    )
    lote_proximo = FakeLote(
        id=uuid.uuid4(),
        codigo_lote="LOT-P",
        medicamento_nombre="Amoxicilina",
        stock_actual=20,
        precio_unitario=Decimal("10.00"),
        fecha_vencimiento=date(2026, 7, 30),  # exactamente 90 días
    )
    lote_vigente = FakeLote(
        id=uuid.uuid4(),
        codigo_lote="LOT-OK",
        medicamento_nombre="Paracetamol",
        stock_actual=30,
        precio_unitario=Decimal("4.00"),
        fecha_vencimiento=date(2026, 12, 1),
    )
    repo = FakeLoteRepo([lote_vencido, lote_proximo, lote_vigente])

    resumen = farmacia.evaluar_lotes_vencimiento(repo, reloj=reloj)

    assert lote_vencido.estado == "VENCIDO"
    assert lote_proximo.estado == "PROXIMO_VENCER"
    assert lote_vigente.estado == "VIGENTE"
    assert resumen == {"VIGENTE": 1, "PROXIMO_VENCER": 1, "VENCIDO": 1, "actualizados": 2}


# --- RN-11: Reducción uniforme parametrizable (10% - 20%) sin descuentos manuales ---

def test_rn11_calcula_precio_con_ajuste_parametrizado():
    base, pct, final = farmacia.calcular_precio_final(
        precio_unitario=Decimal("100.00"),
        cantidad=2,
        porcentaje_ajuste=Decimal("0.15"),
    )
    assert base == Decimal("200.00")
    assert pct == Decimal("0.15")
    assert final == Decimal("170.00")


def test_rn11_rechaza_descuento_manual_y_porcentaje_fuera_de_rango():
    with pytest.raises(ReglaNegocioError):
        farmacia.calcular_precio_final(
            precio_unitario=Decimal("100.00"),
            cantidad=1,
            descuento_manual=Decimal("10.00"),
        )

    with pytest.raises(ReglaNegocioError):
        farmacia.calcular_precio_final(
            precio_unitario=Decimal("100.00"),
            cantidad=1,
            porcentaje_ajuste=Decimal("0.25"),
        )


# --- RN-12: Entrega parcial sin agotar stock y solo en lotes vigentes ---

def test_rn12_entrega_parcial_descuenta_stock_y_notifica_django():
    reloj = RelojFijo(datetime(2026, 5, 1, 10, 0, tzinfo=timezone.utc))
    lote = FakeLote(
        id=uuid.uuid4(),
        codigo_lote="LOT-100",
        medicamento_nombre="Omeprazol",
        stock_actual=5,
        precio_unitario=Decimal("20.00"),
        fecha_vencimiento=date(2027, 1, 1),
    )
    lote_repo = FakeLoteRepo([lote])
    disp_repo = FakeDispensacionRepo()
    notificador = FakeNotificadorClinica()
    orden_id = uuid.uuid4()

    disp = farmacia.dispensar_medicamento(
        lote_repo=lote_repo,
        dispensacion_repo=disp_repo,
        lote_id=lote.id,
        cantidad_solicitada=10,
        cantidad_entregada=4,
        orden_id=orden_id,
        reloj=reloj,
        notificador_clinica=notificador,
    )

    assert disp.estado == "PARCIAL"
    assert lote.stock_actual == 1
    assert disp.precio_final == Decimal("68.00")  # 80.00 - 15%
    assert notificador.llamadas[0]["nuevo_estado"] == "PARCIAL"


def test_rn12_rechaza_stock_insuficiente_y_lote_vencido():
    reloj = RelojFijo(datetime(2026, 5, 1, 10, 0, tzinfo=timezone.utc))
    lote_ok = FakeLote(
        id=uuid.uuid4(),
        codigo_lote="LOT-1",
        medicamento_nombre="Omeprazol",
        stock_actual=3,
        precio_unitario=Decimal("10.00"),
        fecha_vencimiento=date(2027, 1, 1),
    )
    lote_vencido = FakeLote(
        id=uuid.uuid4(),
        codigo_lote="LOT-2",
        medicamento_nombre="Omeprazol",
        stock_actual=50,
        precio_unitario=Decimal("10.00"),
        fecha_vencimiento=date(2026, 4, 30),
    )
    lote_repo = FakeLoteRepo([lote_ok, lote_vencido])
    disp_repo = FakeDispensacionRepo()

    with pytest.raises(ReglaNegocioError):
        farmacia.dispensar_medicamento(
            lote_repo=lote_repo,
            dispensacion_repo=disp_repo,
            lote_id=lote_ok.id,
            cantidad_solicitada=5,
            reloj=reloj,
        )

    with pytest.raises(ReglaNegocioError):
        farmacia.dispensar_medicamento(
            lote_repo=lote_repo,
            dispensacion_repo=disp_repo,
            lote_id=lote_vencido.id,
            cantidad_solicitada=2,
            reloj=reloj,
        )


# --- RN-09 y RN-05 en Enfermería ---

def test_rn09_enfermeria_exige_orden_firmada_para_medicacion_y_permite_triaje():
    repo = FakeProcedimientoRepo()
    paciente_id = uuid.uuid4()

    # Triaje sin orden sí permitido
    triaje = enfermeria.registrar_procedimiento(
        procedimiento_repo=repo,
        paciente_id=paciente_id,
        tipo_procedimiento="Triaje inicial",
        requiere_medicacion=False,
        prioridad_triaje="AMARILLO",
        signos_vitales_json={"pa": "120/80"},
    )
    assert triaje.prioridad_triaje == "AMARILLO"

    # Medicación sin orden firmada debe fallar (422)
    with pytest.raises(ReglaNegocioError):
        enfermeria.registrar_procedimiento(
            procedimiento_repo=repo,
            paciente_id=paciente_id,
            tipo_procedimiento="Aplicación antibiótico IV",
            requiere_medicacion=True,
            orden_id=uuid.uuid4(),
            orden_firmada=False,
        )

    # Con orden firmada sí permitido
    proc = enfermeria.registrar_procedimiento(
        procedimiento_repo=repo,
        paciente_id=paciente_id,
        tipo_procedimiento="Aplicación antibiótico IV",
        requiere_medicacion=True,
        orden_id=uuid.uuid4(),
        orden_firmada=True,
    )
    assert proc.estado == "REGISTRADO"


def test_rn05_enfermeria_anula_con_motivo_y_prohibe_borrado_fisico():
    repo = FakeProcedimientoRepo()
    proc = enfermeria.registrar_procedimiento(
        procedimiento_repo=repo,
        paciente_id=uuid.uuid4(),
        tipo_procedimiento="Control signos",
    )

    with pytest.raises(ReglaNegocioError):
        enfermeria.bloquear_borrado_fisico()

    with pytest.raises(ReglaNegocioError):
        enfermeria.anular_procedimiento(repo, proc.id, motivo="")

    anulado = enfermeria.anular_procedimiento(repo, proc.id, motivo="Registro duplicado")
    assert anulado.estado == "ANULADO"
    assert "Registro duplicado" in anulado.observaciones
