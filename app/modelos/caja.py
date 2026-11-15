from app import db
from app.utils import ahora


class Caja(db.Model):
    """Tabla 'cajas': cada vez que se abre y se cierra la caja del dia.

    Una caja esta ABIERTA mientras fecha_cierre este vacia (None).

    Como se calcula el efectivo esperado al cerrar (ver el diseno de Figma):
        esperado = monto_inicial + ventas en efectivo + abonos recibidos
    Las ventas y los abonos se buscan entre fecha_apertura y fecha_cierre.
    Las ventas a fiado NO se suman al efectivo.
    """

    __tablename__ = "cajas"

    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False)  # quien la abrio
    fecha_apertura = db.Column(db.DateTime, nullable=False, default=ahora)
    monto_inicial = db.Column(db.Numeric(10, 2), nullable=False, default=0)  # "dinero de apertura"

    # Estos 4 se llenan al CERRAR la caja
    fecha_cierre = db.Column(db.DateTime, nullable=True)
    monto_esperado = db.Column(db.Numeric(10, 2), nullable=True)  # lo que el sistema calcula
    monto_contado = db.Column(db.Numeric(10, 2), nullable=True)  # lo que el usuario conto
    diferencia = db.Column(db.Numeric(10, 2), nullable=True)  # contado - esperado

    nota = db.Column(db.String(200), nullable=True)

    usuario = db.relationship("Usuario")

    @property
    def abierta(self):
        return self.fecha_cierre is None
