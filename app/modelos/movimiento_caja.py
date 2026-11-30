from app import db
from app.utils import ahora


class MovimientoCaja(db.Model):
    """Ingresos y egresos manuales registrados en una caja."""

    __tablename__ = "movimientos_caja"

    id = db.Column(db.Integer, primary_key=True)

    caja_id = db.Column(
        db.Integer,
        db.ForeignKey("cajas.id"),
        nullable=False
    )

    usuario_id = db.Column(
        db.Integer,
        db.ForeignKey("usuarios.id"),
        nullable=False
    )

    tipo = db.Column(db.String(10), nullable=False)
    concepto = db.Column(db.String(200), nullable=False)
    monto = db.Column(db.Numeric(10, 2), nullable=False)
    fecha = db.Column(db.DateTime, nullable=False, default=ahora)

    caja = db.relationship(
        "Caja",
        backref=db.backref("movimientos", lazy=True)
    )

    usuario = db.relationship("Usuario")
