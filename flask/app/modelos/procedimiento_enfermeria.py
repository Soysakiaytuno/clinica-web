import uuid
from datetime import datetime, timezone
from sqlalchemy.dialects.postgresql import JSONB, UUID
from app.modelos.base import db


class ProcedimientoEnfermeria(db.Model):
    __tablename__ = "procedimientos_enfermeria"
    __table_args__ = (
        db.Index("idx_proc_enfermeria_orden", "orden_id"),
        db.Index("idx_proc_enfermeria_paciente", "paciente_id"),
        db.Index("idx_proc_enfermeria_estado", "estado"),
        {"schema": "operaciones"},
    )

    id = db.Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    # Referencia logica sin FK fisica cruzada al esquema clinica
    orden_id = db.Column(UUID(as_uuid=True), nullable=True)
    paciente_id = db.Column(UUID(as_uuid=True), nullable=False)
    enfermero_id = db.Column(UUID(as_uuid=True), nullable=True)
    tipo_procedimiento = db.Column(db.String(100), nullable=False)
    prioridad_triaje = db.Column(db.String(20), nullable=True)
    signos_vitales_json = db.Column(JSONB, nullable=True)
    observaciones = db.Column(db.Text, nullable=False, default="")
    estado = db.Column(db.String(30), nullable=False, default="REGISTRADO")
    realizado_en = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    actualizado_en = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    def __repr__(self) -> str:
        return f"<ProcedimientoEnfermeria {self.id} ({self.tipo_procedimiento})>"
