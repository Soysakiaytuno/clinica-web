"""Repositorios Fake en memoria y entidades ligeras para pruebas sin PostgreSQL."""

from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from decimal import Decimal
import uuid


@dataclass
class FakePersonal:
    id: uuid.UUID
    usuario_id: uuid.UUID


@dataclass
class FakeCita:
    id: uuid.UUID
    paciente_id: uuid.UUID
    medico_id: uuid.UUID
    medico: FakePersonal
    tipo: str = "NORMAL"
    estado: str = "PROGRAMADA"
    consulta_origen_id: uuid.UUID | None = None
    fecha_hora_programada: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    fecha_hora_atencion: datetime | None = None
    motivo_consulta: str = ""
    diagnostico: str = ""
    observaciones: str = ""


@dataclass
class FakeAuditoria:
    id: uuid.UUID
    usuario_id: uuid.UUID | None
    entidad: str
    entidad_id: uuid.UUID | None
    accion: str
    motivo: str
    detalle_json: dict


@dataclass
class FakeAusencia:
    id: uuid.UUID
    personal_id: uuid.UUID
    fecha_inicio: date
    fecha_fin: date
    motivo: str
    estado: str = "PENDIENTE"
    suplente_id: uuid.UUID | None = None


@dataclass
class FakeLote:
    id: uuid.UUID
    codigo_lote: str
    medicamento_nombre: str
    stock_actual: int
    precio_unitario: Decimal
    fecha_vencimiento: date
    es_controlado: bool = False
    es_venta_libre: bool = False
    estado: str = "VIGENTE"


@dataclass
class FakeDispensacion:
    id: uuid.UUID
    lote_id: uuid.UUID
    cantidad: int
    precio_base: Decimal
    porcentaje_ajuste: Decimal
    precio_final: Decimal
    estado: str
    orden_id: uuid.UUID | None = None
    paciente_id: uuid.UUID | None = None
    dispensado_por_id: uuid.UUID | None = None
    observaciones: str = ""


@dataclass
class FakeProcedimiento:
    id: uuid.UUID
    paciente_id: uuid.UUID
    tipo_procedimiento: str
    estado: str = "REGISTRADO"
    orden_id: uuid.UUID | None = None
    enfermero_id: uuid.UUID | None = None
    prioridad_triaje: str | None = None
    signos_vitales_json: dict | None = None
    observaciones: str = ""


@dataclass
class FakeMuestra:
    id: uuid.UUID
    orden_id: uuid.UUID
    tipo_muestra: str
    paciente_id: uuid.UUID | None = None
    es_emergencia: bool = False
    es_prueba_sensible: bool = False
    condiciones_cumplidas: bool = True
    estado: str = "PENDIENTE"
    resultado: str = ""
    confirmado_por_medico_id: uuid.UUID | None = None
    recibida_en: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class FakeCitaRepo:
    def __init__(self, citas: list[FakeCita] | None = None):
        self._items = {c.id: c for c in (citas or [])}

    def obtener_por_id(self, consulta_id):
        return self._items.get(consulta_id)

    def crear(self, **kwargs):
        medico_id = kwargs["medico_id"]
        cita = FakeCita(
            id=uuid.uuid4(),
            medico=FakePersonal(id=medico_id, usuario_id=uuid.uuid4()),
            **kwargs,
        )
        self._items[cita.id] = cita
        return cita

    def actualizar(self, cita, **cambios):
        for campo, valor in cambios.items():
            setattr(cita, campo, valor)
        return cita


class FakeAuditoriaRepo:
    def __init__(self):
        self.eventos: list[FakeAuditoria] = []

    def crear_evento(self, **kwargs):
        evento = FakeAuditoria(id=uuid.uuid4(), **kwargs)
        self.eventos.append(evento)
        return evento


class FakeAusenciaRepo:
    def __init__(self, ausencias: list[FakeAusencia] | None = None):
        self._items = {a.id: a for a in (ausencias or [])}

    def obtener_por_id(self, ausencia_id):
        return self._items.get(ausencia_id)

    def crear(self, **kwargs):
        ausencia = FakeAusencia(id=uuid.uuid4(), **kwargs)
        self._items[ausencia.id] = ausencia
        return ausencia

    def actualizar(self, ausencia, **cambios):
        for campo, valor in cambios.items():
            setattr(ausencia, campo, valor)
        return ausencia


class FakeLoteRepo:
    def __init__(self, lotes: list[FakeLote] | None = None):
        self._items = {l.id: l for l in (lotes or [])}

    def obtener_por_id(self, lote_id):
        return self._items.get(lote_id)

    def listar_todos(self):
        return list(self._items.values())

    def actualizar_estado(self, lote, nuevo_estado: str):
        lote.estado = nuevo_estado
        return lote

    def descontar_stock(self, lote, cantidad: int):
        lote.stock_actual -= cantidad
        return lote


class FakeDispensacionRepo:
    def __init__(self):
        self.items: list[FakeDispensacion] = []

    def crear(self, **kwargs):
        disp = FakeDispensacion(id=uuid.uuid4(), **kwargs)
        self.items.append(disp)
        return disp


class FakeProcedimientoRepo:
    def __init__(self, items: list[FakeProcedimiento] | None = None):
        self._items = {p.id: p for p in (items or [])}

    def obtener_por_id(self, proc_id):
        return self._items.get(proc_id)

    def crear(self, **kwargs):
        proc = FakeProcedimiento(id=uuid.uuid4(), **kwargs)
        self._items[proc.id] = proc
        return proc

    def actualizar(self, proc, **cambios):
        for campo, valor in cambios.items():
            setattr(proc, campo, valor)
        return proc


class FakeMuestraRepo:
    """Repositorio en memoria listo para las pruebas unitarias de laboratorio (Práctica #1)."""

    def __init__(self, items: list[FakeMuestra] | None = None):
        self._items = {m.id: m for m in (items or [])}

    def obtener_por_id(self, muestra_id):
        return self._items.get(muestra_id)

    def crear(self, **kwargs):
        muestra = FakeMuestra(id=uuid.uuid4(), **kwargs)
        self._items[muestra.id] = muestra
        return muestra

    def actualizar(self, muestra, **cambios):
        for campo, valor in cambios.items():
            setattr(muestra, campo, valor)
        return muestra


class FakeNotificadorClinica:
    """Simula la sincronización HTTP Flask -> Django sin realizar llamadas de red."""

    def __init__(self):
        self.llamadas: list[dict] = []

    def actualizar_estado_receta(self, receta_id, nuevo_estado: str, motivo: str = ""):
        self.llamadas.append(
            {"receta_id": receta_id, "nuevo_estado": nuevo_estado, "motivo": motivo}
        )
