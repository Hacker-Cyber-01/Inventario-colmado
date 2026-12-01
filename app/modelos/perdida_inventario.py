
from app import db
from app.utils import ahora


class PerdidaInventario(db.Model):
    """Registra productos perdidos, vencidos o dañados."""

    __tablename__ = "perdidas_inventario"

    id = db.Column(db.Integer, primary_key=True)

    producto_id = db.Column(
        db.Integer,
        db.ForeignKey("productos.id"),
        nullable=False
    )

    usuario_id = db.Column(
        db.Integer,
        db.ForeignKey("usuarios.id"),
        nullable=False
    )

    cantidad = db.Column(db.Integer, nullable=False)

    costo_unitario = db.Column(db.Numeric(10, 2), nullable=False)

    motivo = db.Column(db.String(30), nullable=False)

    descripcion = db.Column(db.String(250), nullable=True)

    fecha = db.Column(db.DateTime, nullable=False, default=ahora)

    producto = db.relationship("Producto")
    usuario = db.relationship("Usuario")

    @property
    def perdida_total(self):
        return self.cantidad * self.costo_unitario
