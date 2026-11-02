from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app import db, login_manager


class Usuario(UserMixin, db.Model):
    """Tabla 'usuarios': quien puede entrar al sistema."""

    __tablename__ = "usuarios"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    usuario = db.Column(db.String(50), unique=True, nullable=False)
    clave_hash = db.Column(db.String(255), nullable=False)
    # Roles: "admin" (el dueno) o "encargado" (el que atiende)
    rol = db.Column(db.String(20), nullable=False, default="encargado")

    def poner_clave(self, clave):
        """Guarda la clave ENCRIPTADA. Nunca se guarda la clave real."""
        self.clave_hash = generate_password_hash(clave)

    def revisar_clave(self, clave):
        """Compara la clave escrita con la encriptada."""
        return check_password_hash(self.clave_hash, clave)

    @property
    def es_admin(self):
        return self.rol == "admin"


@login_manager.user_loader
def cargar_usuario(user_id):
    """Flask-Login usa esto para saber quien tiene la sesion abierta."""
    return db.session.get(Usuario, int(user_id))
