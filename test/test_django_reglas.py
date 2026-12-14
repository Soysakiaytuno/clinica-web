from datetime import date, datetime, timezone
import uuid
import pytest

from clinica.servicio import auditoria_service, ausencias_service, citas_service
from clinica.servicio.excepciones import PermisoDenegadoError, ReglaNegocioError
from clinica.servicio.reglas_config import RelojFijo
from fakes import (
    FakeAuditoriaRepo,
    FakeAusenciaRepo,
    FakeCita,
    FakeCitaRepo,
    FakePersonal,
)


def _crear_cita_base(estado="COMPLETADA", fecha_atencion=None):
    medico_usuario_id = uuid.uuid4()
    medico = FakePersonal(id=uuid.uuid4(), usuario_id=medico_usuario_id)
    return FakeCita(
        id=uuid.uuid4(),
        paciente_id=uuid.uuid4(),
        medico_id=medico.id,
        medico=medico,
        estado=estado,
        fecha_hora_programada=datetime(2026, 5, 1, 9, 0, tzinfo=timezone.utc),
        fecha_hora_atencion=fecha_atencion,
    )


# --- RN-02: Ventana de reconsulta médica (3 a 5 días) ---

@pytest.mark.parametrize("dias_despues", [3, 4, 5])
def test_rn02_reconsulta_dentro_de_ventana_valida(dias_despues):
    origen = _crear_cita_base(
        fecha_atencion=datetime(2026, 5, 1, 10, 0, tzinfo=timezone.utc)
    )
    cita_repo = FakeCitaRepo([origen])

    reconsulta = citas_service.crear_reconsulta(
        cita_repo=cita_repo,
        consulta_origen_id=origen.id,
        medico_id=origen.medico_id,
        fecha_hora_programada=datetime(2026, 5, 1 + dias_despues, 10, 0, tzinfo=timezone.utc),
        motivo_consulta="Seguimiento",
    )

    assert reconsulta.tipo == "RECONSULTA"
    assert reconsulta.consulta_origen_id == origen.id


@pytest.mark.parametrize("dias_despues", [2, 6])
def test_rn02_reconsulta_fuera_de_ventana_falla_422(dias_despues):
    origen = _crear_cita_base(
        fecha_atencion=datetime(2026, 5, 1, 10, 0, tzinfo=timezone.utc)
    )
    cita_repo = FakeCitaRepo([origen])

    with pytest.raises(ReglaNegocioError):
        citas_service.crear_reconsulta(
            cita_repo=cita_repo,
            consulta_origen_id=origen.id,
            medico_id=origen.medico_id,
            fecha_hora_programada=datetime(2026, 5, 1 + dias_despues, 10, 0, tzinfo=timezone.utc),
        )


# --- RN-04: No edición de consulta de otro médico (403) ---

def test_rn04_otro_medico_no_puede_editar_consulta():
    consulta = _crear_cita_base(estado="EN_CURSO")
    cita_repo = FakeCitaRepo([consulta])
    auditoria_repo = FakeAuditoriaRepo()
    otro_usuario_id = uuid.uuid4()

    with pytest.raises(PermisoDenegadoError):
        citas_service.editar_consulta(
            cita_repo=cita_repo,
            auditoria_repo=auditoria_repo,
            consulta_id=consulta.id,
            usuario_actual_id=otro_usuario_id,
            diagnostico="Intento no autorizado",
        )


def test_rn04_medico_autor_puede_completar_su_consulta():
    consulta = _crear_cita_base(estado="EN_CURSO")
    cita_repo = FakeCitaRepo([consulta])
    auditoria_repo = FakeAuditoriaRepo()
    reloj = RelojFijo(datetime(2026, 5, 1, 11, 30, tzinfo=timezone.utc))

    actualizada = citas_service.editar_consulta(
        cita_repo=cita_repo,
        auditoria_repo=auditoria_repo,
        consulta_id=consulta.id,
        usuario_actual_id=consulta.medico.usuario_id,
        diagnostico="Faringitis leve",
        nuevo_estado="COMPLETADA",
        reloj=reloj,
    )

    assert actualizada.estado == "COMPLETADA"
    assert actualizada.diagnostico == "Faringitis leve"
    assert actualizada.fecha_hora_atencion == reloj.ahora()


# --- RN-05: Inmutabilidad (cero DELETE físico y motivo obligatorio en auditoría) ---

def test_rn05_bloquea_borrado_fisico_y_exige_motivo_al_anular():
    with pytest.raises(ReglaNegocioError):
        auditoria_service.bloquear_borrado_fisico("CitaConsulta")

    cita = _crear_cita_base(estado="PROGRAMADA")
    cita_repo = FakeCitaRepo([cita])
    auditoria_repo = FakeAuditoriaRepo()

    with pytest.raises(ReglaNegocioError):
        citas_service.anular_cita(
            cita_repo=cita_repo,
            auditoria_repo=auditoria_repo,
            consulta_id=cita.id,
            usuario_actual_id=cita.medico.usuario_id,
            motivo="   ",
        )

    anulada = citas_service.anular_cita(
        cita_repo=cita_repo,
        auditoria_repo=auditoria_repo,
        consulta_id=cita.id,
        usuario_actual_id=cita.medico.usuario_id,
        motivo="Paciente solicitó cancelación",
    )
    assert anulada.estado == "CANCELADA"
    assert len(auditoria_repo.eventos) == 1
    assert auditoria_repo.eventos[0].accion == "ANULAR"


# --- RN-06: Reprogramación de cita no realizada enlazando consulta_origen ---

def test_rn06_reprogramar_cita_no_asistio_crea_enlace():
    cita = _crear_cita_base(estado="NO_ASISTIO")
    cita_repo = FakeCitaRepo([cita])
    auditoria_repo = FakeAuditoriaRepo()

    nueva = citas_service.reprogramar_cita(
        cita_repo=cita_repo,
        auditoria_repo=auditoria_repo,
        consulta_id=cita.id,
        nueva_fecha_hora=datetime(2026, 5, 10, 15, 0, tzinfo=timezone.utc),
        usuario_actual_id=cita.medico.usuario_id,
        motivo="No pudo asistir por viaje",
    )

    assert cita.estado == "REPROGRAMADA"
    assert nueva.consulta_origen_id == cita.id
    assert nueva.estado == "PROGRAMADA"
    assert len(auditoria_repo.eventos) == 1


# --- RN-08: Solicitud de ausencia con 7 a 14 días de anticipación ---

@pytest.mark.parametrize("dias_anticipacion", [7, 10, 14])
def test_rn08_ausencia_dentro_de_7_a_14_dias_valida(dias_anticipacion):
    reloj = RelojFijo(datetime(2026, 5, 1, 8, 0, tzinfo=timezone.utc))
    repo = FakeAusenciaRepo()

    ausencia = ausencias_service.solicitar_ausencia(
        ausencia_repo=repo,
        personal_id=uuid.uuid4(),
        fecha_inicio=date(2026, 5, 1 + dias_anticipacion),
        fecha_fin=date(2026, 5, 2 + dias_anticipacion),
        motivo="Congreso médico",
        reloj=reloj,
    )
    assert ausencia.estado == "PENDIENTE"


@pytest.mark.parametrize("dias_anticipacion", [6, 15])
def test_rn08_ausencia_fuera_de_rango_falla_422(dias_anticipacion):
    reloj = RelojFijo(datetime(2026, 5, 1, 8, 0, tzinfo=timezone.utc))
    repo = FakeAusenciaRepo()

    with pytest.raises(ReglaNegocioError):
        ausencias_service.solicitar_ausencia(
            ausencia_repo=repo,
            personal_id=uuid.uuid4(),
            fecha_inicio=date(2026, 5, 1 + dias_anticipacion),
            fecha_fin=date(2026, 5, 2 + dias_anticipacion),
            motivo="Viaje personal",
            reloj=reloj,
        )


def test_rn08_aprobar_ausencia_exige_suplente():
    reloj = RelojFijo(datetime(2026, 5, 1, 8, 0, tzinfo=timezone.utc))
    repo = FakeAusenciaRepo()
    auditoria_repo = FakeAuditoriaRepo()
    ausencia = ausencias_service.solicitar_ausencia(
        ausencia_repo=repo,
        personal_id=uuid.uuid4(),
        fecha_inicio=date(2026, 5, 10),
        fecha_fin=date(2026, 5, 12),
        motivo="Capacitación",
        reloj=reloj,
    )

    with pytest.raises(ReglaNegocioError):
        ausencias_service.resolver_ausencia(
            ausencia_repo=repo,
            auditoria_repo=auditoria_repo,
            ausencia_id=ausencia.id,
            nuevo_estado="APROBADA",
            usuario_admin_id=uuid.uuid4(),
            suplente_id=None,
        )

    aprobada = ausencias_service.resolver_ausencia(
        ausencia_repo=repo,
        auditoria_repo=auditoria_repo,
        ausencia_id=ausencia.id,
        nuevo_estado="APROBADA",
        usuario_admin_id=uuid.uuid4(),
        suplente_id=uuid.uuid4(),
    )
    assert aprobada.estado == "APROBADA"
    assert len(auditoria_repo.eventos) == 1
