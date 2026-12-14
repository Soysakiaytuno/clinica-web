from datetime import datetime, timezone
import uuid
import pytest

from app.servicio import laboratorio
from app.servicio.excepciones import PermisoDenegadoError, ReglaNegocioError
from app.servicio.reglas_config import RelojFijo
from fakes import FakeMuestraRepo

def test_rn03_recepcion_rutina_antes_de_las_12_es_valida():
    # Arrange
    repo = FakeMuestraRepo()
    reloj = RelojFijo(datetime(2026, 5, 1, 11, 30, tzinfo=timezone.utc))

    # Act
    muestra = laboratorio.recepcionar_muestra(
        muestra_repo=repo,
        orden_id=uuid.uuid4(),
        tipo_muestra="Hemograma",
        orden_firmada=True,
        condiciones_cumplidas=True,
        reloj=reloj,
    )

    # Assert
    assert muestra.estado == "TOMADA"
    assert muestra.recibida_en == reloj.ahora()

def test_rn09_rechaza_muestra_sin_orden_firmada():
    with pytest.raises(ReglaNegocioError):
        laboratorio.recepcionar_muestra(
            muestra_repo=FakeMuestraRepo(),
            orden_id=uuid.uuid4(),
            tipo_muestra="Hemograma",
            orden_firmada=False,
        )

def test_rn03_rechaza_rutina_despues_de_las_12_o_sin_condiciones():
    reloj = RelojFijo(datetime(2026, 5, 1, 12, 30, tzinfo=timezone.utc))
    with pytest.raises(ReglaNegocioError):
        laboratorio.recepcionar_muestra(
            muestra_repo=FakeMuestraRepo(),
            orden_id=uuid.uuid4(),
            tipo_muestra="Hemograma",
            orden_firmada=True,
            condiciones_cumplidas=True,
            reloj=reloj,
        )

    reloj = RelojFijo(datetime(2026, 5, 1, 11, 30, tzinfo=timezone.utc))
    with pytest.raises(ReglaNegocioError):
        laboratorio.recepcionar_muestra(
            muestra_repo=FakeMuestraRepo(),
            orden_id=uuid.uuid4(),
            tipo_muestra="Hemograma",
            orden_firmada=True,
            condiciones_cumplidas=False,
            reloj=reloj,
        )

def test_rn03_emergencia_despues_de_las_12_es_permitida():
    reloj = RelojFijo(datetime(2026, 5, 1, 12, 30, tzinfo=timezone.utc))
    muestra = laboratorio.recepcionar_muestra(
        muestra_repo=FakeMuestraRepo(),
        orden_id=uuid.uuid4(),
        tipo_muestra="Hemograma",
        orden_firmada=True,
        es_emergencia=True,
        condiciones_cumplidas=True,
        reloj=reloj,
    )
    assert muestra.estado == "TOMADA"

def test_rn10_prueba_sensible_bloqueada_al_paciente_hasta_confirmacion_medica():
    repo = FakeMuestraRepo()
    reloj = RelojFijo(datetime(2026, 5, 1, 10, 0, tzinfo=timezone.utc))

    # 1. Recepcionar muestra sensible a las 10:00 (nace en estado "TOMADA")
    muestra = laboratorio.recepcionar_muestra(
        muestra_repo=repo,
        orden_id=uuid.uuid4(),
        tipo_muestra="VIH",
        orden_firmada=True,
        es_prueba_sensible=True,
        condiciones_cumplidas=True,
        reloj=reloj,
    )

    # 2. Avanzar por la máquina de estados: TOMADA -> EN_PROCESO -> PEND_CONFIRMACION
    laboratorio.actualizar_estado_muestra(repo, muestra.id, "EN_PROCESO")
    laboratorio.actualizar_estado_muestra(
        repo, muestra.id, "PEND_CONFIRMACION", resultado="Reactivo - pendiente"
    )

    # 3. Estando en PEND_CONFIRMACION, validar sin médico debe fallar (RN-10 -> 422)
    with pytest.raises(ReglaNegocioError):
        laboratorio.actualizar_estado_muestra(
            muestra_repo=repo,
            muestra_id=muestra.id,
            nuevo_estado="VALIDADA",
            confirmado_por_medico_id=None,
        )

    # 4. Estando en PEND_CONFIRMACION, el PACIENTE NO puede verla (RN-10 -> 403)
    with pytest.raises(PermisoDenegadoError):
        laboratorio.verificar_visibilidad_muestra(muestra, rol_usuario="PACIENTE")

    # 5. Ahora el médico confirma y pasa a VALIDADA
    laboratorio.actualizar_estado_muestra(
        muestra_repo=repo,
        muestra_id=muestra.id,
        nuevo_estado="VALIDADA",
        confirmado_por_medico_id=uuid.uuid4(),
    )

    # 6. Ya validada y confirmada por médico, el PACIENTE sí puede verla (sin error)
    laboratorio.verificar_visibilidad_muestra(muestra, rol_usuario="PACIENTE")