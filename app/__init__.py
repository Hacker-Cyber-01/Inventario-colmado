import csv
import os
from decimal import Decimal

import click
from flask import Flask
from flask_login import LoginManager
from flask_login import current_user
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

    # Crear las tablas que todavía no existan
    with app.app_context():
        db.create_all()

    # Registrar un blueprint por modulo. Cada modulo vive en app/rutas/
    # Para agregar un modulo nuevo: crear su archivo y sumarlo a esta lista.
    from app.rutas import auth, caja, clientes, inicio, perdidas, productos, ventas

    for modulo in (auth, inicio, productos, ventas, clientes, caja, perdidas):
        app.register_blueprint(modulo.bp)

    # Filtro para las plantillas: {{ producto.precio|dinero }}  ->  RD$150
    from app.utils import dinero, enlace_cobro

    app.jinja_env.filters["dinero"] = dinero
    app.jinja_env.globals["enlace_cobro"] = enlace_cobro  # cobro por WhatsApp

    @app.context_processor
    def inyectar_notificaciones_stock():
        """Inyecta en todas las plantillas la lista de productos que hay que reponer."""
        from flask_login import current_user
        from app.modelos import Producto

        if not current_user.is_authenticated:
        
            return {"productos_reponer": []}

        productos = (
            Producto.query.filter_by(activo=True).all()
            if hasattr(Producto, "activo")
            else Producto.query.all()
        )
        bajos = [
            p for p in productos
            if (getattr(p, "stock_bajo", None) is True)
            or (
                p.stock is not None
                and p.stock_minimo is not None
                and p.stock <= p.stock_minimo
            )
        ]
        return {"productos_reponer": bajos}

    registrar_comandos(app)
    return app


def registrar_comandos(app):
    """Comandos para la terminal, por ejemplo: flask --app run init-db"""

    @app.cli.command("init-db")
    def init_db():
        """Crea las tablas y carga datos de demostracion."""
        from app.modelos.cliente import Cliente
        from app.modelos.producto import Producto
        from app.modelos.usuario import Usuario

        # En el hosting existe DATABASE_URL. Ahi NO se permiten las claves de
        # demostracion: hay que definir ADMIN_PASSWORD y ENCARGADO_PASSWORD.
        en_hosting = bool(os.environ.get("DATABASE_URL"))
        clave_admin = os.environ.get("ADMIN_PASSWORD")
        clave_encargado = os.environ.get("ENCARGADO_PASSWORD")

        if en_hosting and not (clave_admin and clave_encargado):
            raise click.ClickException(
                "Faltan las variables ADMIN_PASSWORD y ENCARGADO_PASSWORD "
                "(ver DESPLIEGUE.md)."
            )

        # En tu computadora, si no las defines, se usan las de demostracion
        clave_admin = clave_admin or "Admin_Noviembre_2026"
        clave_encargado = clave_encargado or " Encargado_Noviembre_2026"

        db.create_all()

        # Los usuarios solo se crean si no existen. Si ya existen, sus claves
        # NO cambian aunque cambies las variables de entorno.
        if not Usuario.query.filter_by(usuario="admin").first():
            admin = Usuario(nombre="Due\u00f1o del colmado", usuario="admin", rol="admin")
            admin.poner_clave(clave_admin)
            db.session.add(admin)

        # Si la base es vieja, el nombre quedo sin la n con tilde: se corrige
        admin_existente = Usuario.query.filter_by(usuario="admin").first()
        if admin_existente and admin_existente.nombre == "Dueno del colmado":
            admin_existente.nombre = "Due\u00f1o del colmado"

        if not Usuario.query.filter_by(usuario="encargado").first():
            encargado = Usuario(nombre="Encargado de turno", usuario="encargado", rol="encargado")
            encargado.poner_clave(clave_encargado)
            db.session.add(encargado)

        # Productos de demostracion: salen de app/datos/productos_demo.csv
        # (la lista real de un colmado que preparo Jazmin). Para cambiarlos,
        # edita ese archivo (se abre con Excel) y vuelve a correr init-db
        # con la base vacia.
        if Producto.query.count() == 0:
            ruta_csv = os.path.join(os.path.dirname(__file__), "datos", "productos_demo.csv")
            with open(ruta_csv, encoding="utf-8", newline="") as archivo:
                for fila in csv.DictReader(archivo):
                    db.session.add(
                        Producto(
                            nombre=fila["nombre"],
                            categoria=fila["categoria"],
                            precio=Decimal(fila["precio"]),
                            costo=Decimal(fila["costo"]),
                            stock=int(fila["stock"]),
                            stock_minimo=int(fila["stock_minimo"]),
                        )
                    )

        # Clientes de demostracion para probar el fiado
        if Cliente.query.count() == 0:
            for nombre, telefono in [
                ("Mar\u00eda P\u00e9rez", "809-555-0142"),
                ("Jos\u00e9 Ram\u00edrez", "809-555-0177"),
                ("Ana de la Cruz", "829-555-0199"),
            ]:
                db.session.add(Cliente(nombre=nombre, telefono=telefono))

        db.session.commit()
        if en_hosting:
            print("Listo. Base de datos preparada (usuarios: admin y encargado).")
        else:
            print("Listo. Usuarios: admin/Admin_Noviembre_2026 y encargado/Encargado_Noviembre_2026")
