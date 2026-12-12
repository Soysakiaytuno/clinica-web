import uuid
from datetime import datetime, timezone
from sqlalchemy.dialects.postgresql import UUID
from app.modelos.base import db


class LoteFarmacia(db.Model):
    __tablename__ = "lotes_farmacia"
    __table_args__ = (
        db.Index("idx_lote_medicamento_venc", "medicamento_nombre", "fecha_vencimiento"),
        db.Index("idx_lote_estado", "estado"),
        {"schema": "operaciones"},
    )

    id = db.Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    codigo_lote = db.Column(db.String(80), unique=True, nullable=False)
    medicamento_nombre = db.Column(db.String(150), nullable=False)
    es_controlado = db.Column(db.Boolean, nullable=False, default=False)
    es_venta_libre = db.Column(db.Boolean, nullable=False, default=False)
    stock_actual = db.Column(db.Integer, nullable=False, default=0)
    precio_unitario = db.Column(db.Numeric(10, 2), nullable=False)
    fecha_vencimiento = db.Column(db.Date, nullable=False)
    estado = db.Column(db.String(30), nullable=False, default="VIGENTE")
    creado_en = db.Column(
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

    dispensaciones = db.relationship("Dispensacion", back_populates="lote", lazy="select")

    def __repr__(self) -> str:
        return f"<LoteFarmacia {self.codigo_lote} ({self.medicamento_nombre})>"
