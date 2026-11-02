from app import db


class Producto(db.Model):
    """Tabla 'productos': lo que vende el colmado."""

    __tablename__ = "productos"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    categoria = db.Column(db.String(60), nullable=False, default="General")
    precio = db.Column(db.Numeric(10, 2), nullable=False, default=0)  # precio de venta
    costo = db.Column(db.Numeric(10, 2), nullable=False, default=0)  # lo que costo comprarlo
    stock = db.Column(db.Integer, nullable=False, default=0)  # cuantas unidades hay
    stock_minimo = db.Column(db.Integer, nullable=False, default=5)  # alerta cuando baja de aqui
    # En vez de borrar de verdad, lo desactivamos: asi las ventas viejas no se rompen
    activo = db.Column(db.Boolean, nullable=False, default=True)

    @property
    def stock_bajo(self):
        """True si el producto esta en o por debajo del minimo."""
        return self.stock <= self.stock_minimo

    @property
    def ganancia_unitaria(self):
        return self.precio - self.costo
