import uuid
from datetime import datetime, timezone
from sqlalchemy.dialects.postgresql import UUID
from app.modelos.base import db


class Dispensacion(db.Model):
    __tablename__ = "dispensaciones"
    __table_args__ = (
        db.Index("idx_dispensacion_orden", "orden_id"),
        db.Index("idx_dispensacion_lote", "lote_id"),
        db.Index("idx_dispensacion_fecha", "dispensado_en"),
        {"schema": "operaciones"},
    )

    id = db.Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    # Referencia logica sin FK fisica cruzada al esquema clinica
    orden_id = db.Column(UUID(as_uuid=True), nullable=True)
    paciente_id = db.Column(UUID(as_uuid=True), nullable=True)
    lote_id = db.Column(
        UUID(as_uuid=True),
        db.ForeignKey("operaciones.lotes_farmacia.id", ondelete="RESTRICT"),
        nullable=False,
    )
    cantidad = db.Column(db.Integer, nullable=False)
    precio_base = db.Column(db.Numeric(10, 2), nullable=False)
    porcentaje_ajuste = db.Column(db.Numeric(5, 2), nullable=False, default=0)
    precio_final = db.Column(db.Numeric(10, 2), nullable=False)
    estado = db.Column(db.String(30), nullable=False, default="COMPLETA")
    dispensado_por_id = db.Column(UUID(as_uuid=True), nullable=True)
    observaciones = db.Column(db.Text, nullable=False, default="")
    dispensado_en = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    lote = db.relationship("LoteFarmacia", back_populates="dispensaciones")

    def __repr__(self) -> str:
        return f"<Dispensacion {self.id} lote={self.lote_id} cant={self.cantidad}>"
