from app import db
from app.utils import ahora


class Venta(db.Model):
    """Tabla 'ventas': una fila por cada venta registrada (la 'factura')."""

    __tablename__ = "ventas"

    id = db.Column(db.Integer, primary_key=True)
    fecha = db.Column(db.DateTime, nullable=False, default=ahora)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False)  # quien vendio
    # Solo se llena cuando la venta es a fiado
    cliente_id = db.Column(db.Integer, db.ForeignKey("clientes.id"), nullable=True)
    total = db.Column(db.Numeric(10, 2), nullable=False)
    # "efectivo" o "fiado"
    metodo_pago = db.Column(db.String(20), nullable=False, default="efectivo")
    # Solo en ventas en efectivo: cuanto entrego el cliente. La devuelta = recibido - total
    recibido = db.Column(db.Numeric(10, 2), nullable=True)

    # Con esto puedes escribir venta.detalles y venta.cliente en vez de hacer consultas
    detalles = db.relationship("DetalleVenta", backref="venta", cascade="all, delete-orphan")
    cliente = db.relationship("Cliente", backref="ventas")
    usuario = db.relationship("Usuario")

    @property
    def devuelta(self):
        """Cuanto se le devolvio al cliente (0 si fue fiado)."""
        if self.metodo_pago != "efectivo" or self.recibido is None:
            return 0
        return self.recibido - self.total

    @property
    def es_fiado(self):
        return self.metodo_pago == "fiado"


class DetalleVenta(db.Model):
    """Tabla 'detalle_venta': los productos de cada venta (una fila por producto)."""

    __tablename__ = "detalle_venta"

    id = db.Column(db.Integer, primary_key=True)
    venta_id = db.Column(db.Integer, db.ForeignKey("ventas.id"), nullable=False)
    producto_id = db.Column(db.Integer, db.ForeignKey("productos.id"), nullable=False)
    cantidad = db.Column(db.Integer, nullable=False)
    # Guardamos el precio y el costo DEL MOMENTO de la venta. Si manana el precio
    # del producto cambia, las ventas viejas no se alteran. El costo sirve para
    # calcular la ganancia (ventas - costo) en el resumen de la caja.
    precio_unitario = db.Column(db.Numeric(10, 2), nullable=False)
    costo_unitario = db.Column(db.Numeric(10, 2), nullable=False, default=0)

    producto = db.relationship("Producto")

    @property
    def subtotal(self):
        return self.precio_unitario * self.cantidad
