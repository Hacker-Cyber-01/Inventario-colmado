from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.modelos.usuario import Usuario

# Un Blueprint es un "grupo de rutas". Aqui van las de inicio de sesion.
bp = Blueprint("auth", __name__)


@bp.route("/login", methods=["GET", "POST"])
def login():
    # Si ya inicio sesion, no tiene sentido mostrarle el login otra vez
    if current_user.is_authenticated:
        return redirect(url_for("inicio.index"))

    if request.method == "POST":
        usuario = request.form.get("usuario", "").strip()
        clave = request.form.get("clave", "")

        persona = Usuario.query.filter_by(usuario=usuario).first()
        if persona and persona.revisar_clave(clave):
            login_user(persona)

            # Si venia de otra pagina, lo devolvemos ahi (solo rutas internas)
            siguiente = request.args.get("next", "")
            if not siguiente.startswith("/") or siguiente.startswith("//"):
                siguiente = url_for("inicio.index")
            return redirect(siguiente)

        flash("Usuario o clave incorrectos.", "danger")

    return render_template("auth/login.html")


@bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Sesion cerrada.", "info")
    return redirect(url_for("auth.login"))


# TODO (modulo Usuarios y acceso): agregar una pantalla para que el admin
# cree, edite y desactive usuarios encargados, y para cambiar la clave.
