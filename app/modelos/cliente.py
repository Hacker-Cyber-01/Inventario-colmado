from decimal import Decimal

from sqlalchemy import func

from app import db
from app.utils import ahora


class Cliente(db.Model):
    """Tabla 'clientes': las personas a quienes se les fia."""

    __tablename__ = "clientes"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    telefono = db.Column(db.String(20), nullable=True)
    activo = db.Column(db.Boolean, nullable=False, default=True)

    @property
    def deuda(self):
        """Cuanto debe el cliente ahora mismo.

        No se guarda en la tabla: se CALCULA siempre.
            deuda = (suma de sus ventas a fiado) - (suma de sus abonos)
        Asi nunca queda desactualizada ni hay que acordarse de actualizarla.
        """
        # Se importa aqui adentro para evitar un import circular entre archivos
        from app.modelos.venta import Venta

        fiado = (
            db.session.query(func.coalesce(func.sum(Venta.total), 0))
            .filter(Venta.cliente_id == self.id, Venta.metodo_pago == "fiado")
            .scalar()
        )
        abonos = (
            db.session.query(func.coalesce(func.sum(PagoFiado.monto), 0))
            .filter(PagoFiado.cliente_id == self.id)
            .scalar()
        )
        return Decimal(str(fiado)) - Decimal(str(abonos))


class PagoFiado(db.Model):
    """Tabla 'pagos_fiado': los abonos que hace un cliente a lo que debe."""

    __tablename__ = "pagos_fiado"

    id = db.Column(db.Integer, primary_key=True)
    cliente_id = db.Column(db.Integer, db.ForeignKey("clientes.id"), nullable=False)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False)  # quien lo recibio
    monto = db.Column(db.Numeric(10, 2), nullable=False)
    fecha = db.Column(db.DateTime, nullable=False, default=ahora)
    nota = db.Column(db.String(200), nullable=True)

    cliente = db.relationship("Cliente", backref="pagos")
    usuario = db.relationship("Usuario")
