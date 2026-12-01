# Cada modelo (tabla) vive en su propio archivo para evitar choques en GitHub.
# Cuando crees el modelo de tu modulo, agrega aqui UNA linea de importacion.

from app.modelos.caja import Caja  # noqa: F401
from app.modelos.cliente import Cliente, PagoFiado  # noqa: F401
from app.modelos.producto import Producto  # noqa: F401
from app.modelos.usuario import Usuario  # noqa: F401
from app.modelos.venta import DetalleVenta, Venta  # noqa: F401
from app.modelos.movimiento_caja import MovimientoCaja  # noqa: F401
from app.modelos.perdida_inventario import PerdidaInventario  # noqa: F401
