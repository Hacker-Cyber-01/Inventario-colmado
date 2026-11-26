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
    # Render entrega "postgres://" (o "postgresql://"). Se cambia a
    # "postgresql+psycopg2://" para decirle a SQLAlchemy que use el conector
    # psycopg2 (el de requirements.txt). Sin esto, las versiones nuevas de
    # SQLAlchemy buscan otro conector (psycopg) y la app no arranca.
    for prefijo in ("postgres://", "postgresql://"):
        if url.startswith(prefijo):
            url = "postgresql+psycopg2://" + url[len(prefijo):]
            break
    return url


def _clave_secreta():
    """Clave que protege las sesiones de los usuarios.

    - En tu computadora usa una clave de desarrollo (no importa si es conocida).
    - En el hosting (cuando existe DATABASE_URL) es OBLIGATORIO definir la
      variable SECRET_KEY. Si no, el programa se detiene para no quedar
      publicado con una clave que todo el mundo conoce.
    """
    clave = os.environ.get("SECRET_KEY")
    if clave:
        return clave
    if os.environ.get("DATABASE_URL"):
        raise RuntimeError(
            "Falta la variable de entorno SECRET_KEY. "
            "Definela en el hosting (ver DESPLIEGUE.md)."
        )
    return "clave-solo-para-desarrollo"


class Config:
    SECRET_KEY = _clave_secreta()
    SQLALCHEMY_DATABASE_URI = _url_base_datos()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
