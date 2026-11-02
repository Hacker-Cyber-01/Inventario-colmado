import os

# Carpeta donde esta este archivo (la raiz del proyecto)
BASE_DIR = os.path.abspath(os.path.dirname(__file__))


def _url_base_datos():
    """Devuelve la direccion de la base de datos.

    - En tu computadora usa SQLite (un archivo llamado colmado.db).
    - En el hosting se define la variable DATABASE_URL y se usa esa.
    """
    url = os.environ.get(
        "DATABASE_URL",
        "sqlite:///" + os.path.join(BASE_DIR, "colmado.db"),
    )
    # Algunos hostings entregan "postgres://" y SQLAlchemy pide "postgresql://"
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    return url


class Config:
    # En el hosting se cambia esta clave con la variable de entorno SECRET_KEY
    SECRET_KEY = os.environ.get("SECRET_KEY", "cambiar-esta-clave-en-produccion")
    SQLALCHEMY_DATABASE_URI = _url_base_datos()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
