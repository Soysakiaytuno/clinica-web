import uuid
from datetime import datetime, timezone
from sqlalchemy.dialects.postgresql import UUID
from app.modelos.base import db


class MuestraLab(db.Model):
    __tablename__ = "muestras_lab"
    __table_args__ = (
        db.Index("idx_muestra_orden", "orden_id"),
        db.Index("idx_muestra_estado", "estado"),
        db.Index("idx_muestra_recibida_en", "recibida_en"),
        {"schema": "operaciones"},
    )

    id = db.Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    # Referencia logica sin FK fisica cruzada al esquema clinica
    orden_id = db.Column(UUID(as_uuid=True), nullable=False)
    paciente_id = db.Column(UUID(as_uuid=True), nullable=True)
    tipo_muestra = db.Column(db.String(100), nullable=False)
    es_emergencia = db.Column(db.Boolean, nullable=False, default=False)
    es_prueba_sensible = db.Column(db.Boolean, nullable=False, default=False)
    condiciones_cumplidas = db.Column(db.Boolean, nullable=False, default=True)
    estado = db.Column(db.String(30), nullable=False, default="PENDIENTE")
    resultado = db.Column(db.Text, nullable=False, default="")
    confirmado_por_medico_id = db.Column(UUID(as_uuid=True), nullable=True)
    recibida_en = db.Column(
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
        return f"<MuestraLab {self.id} orden={self.orden_id} ({self.estado})>"
