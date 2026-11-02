# Cada modelo (tabla) vive en su propio archivo para evitar choques en GitHub.
# Cuando crees el modelo de tu modulo, agrega aqui UNA linea de importacion.

from app.modelos.producto import Producto  # noqa: F401
from app.modelos.usuario import Usuario  # noqa: F401

# Ejemplos de lo que van a agregar los demas modulos:
# from app.modelos.venta import Venta, DetalleVenta   # modulo Punto de venta
# from app.modelos.cliente import Cliente, PagoFiado   # modulo Clientes y fiado
# from app.modelos.caja import Caja                    # modulo Caja
