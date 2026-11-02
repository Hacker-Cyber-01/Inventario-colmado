from flask import Flask
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy

from config import Config

# Estos dos objetos se comparten con todo el proyecto:
#   db            -> la conexion a la base de datos
#   login_manager -> maneja quien tiene la sesion iniciada
db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "auth.login"  # a donde mandar si no ha iniciado sesion
login_manager.login_message = "Entra con tu usuario para continuar."
login_manager.login_message_category = "warning"


def create_app():
    """Crea y configura la aplicacion (patron 'app factory' de Flask)."""
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)

    # Importar los modelos hace que SQLAlchemy conozca las tablas
    from app import modelos  # noqa: F401

    # Registrar un blueprint por modulo. Cada modulo vive en app/rutas/
    # Para agregar un modulo nuevo: crear su archivo y sumarlo a esta lista.
    from app.rutas import auth, caja, clientes, inicio, productos, ventas

    for modulo in (auth, inicio, productos, ventas, clientes, caja):
        app.register_blueprint(modulo.bp)

    registrar_comandos(app)
    return app


def registrar_comandos(app):
    """Comandos para la terminal, por ejemplo: flask --app run init-db"""

    @app.cli.command("init-db")
    def init_db():
        """Crea las tablas y carga datos de demostracion."""
        from app.modelos.producto import Producto
        from app.modelos.usuario import Usuario

        db.create_all()

        # Usuarios de demostracion (cambiar las claves en produccion)
        if not Usuario.query.filter_by(usuario="admin").first():
            admin = Usuario(nombre="Dueno del colmado", usuario="admin", rol="admin")
            admin.poner_clave("admin123")
            db.session.add(admin)

        if not Usuario.query.filter_by(usuario="encargado").first():
            encargado = Usuario(nombre="Encargado de turno", usuario="encargado", rol="encargado")
            encargado.poner_clave("encargado123")
            db.session.add(encargado)

        # Productos de demostracion
        if Producto.query.count() == 0:
            demo = [
                ("Arroz 5 lb", "Granos", 150, 120, 40, 10),
                ("Habichuelas rojas 1 lb", "Granos", 70, 55, 25, 10),
                ("Aceite 1 L", "Despensa", 210, 175, 4, 6),
                ("Leche en polvo 400 g", "Lacteos", 340, 290, 12, 5),
                ("Huevos (unidad)", "Despensa", 9, 7, 3, 30),
                ("Refresco 2 L", "Bebidas", 95, 70, 18, 8),
                ("Pan de agua", "Panaderia", 6, 4, 60, 20),
                ("Jabon de cuaba", "Limpieza", 35, 25, 2, 5),
            ]
            for nombre, categoria, precio, costo, stock, minimo in demo:
                db.session.add(
                    Producto(
                        nombre=nombre,
                        categoria=categoria,
                        precio=precio,
                        costo=costo,
                        stock=stock,
                        stock_minimo=minimo,
                    )
                )

        db.session.commit()
        print("Listo. Usuarios: admin/admin123 y encargado/encargado123")
