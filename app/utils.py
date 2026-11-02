from functools import wraps

from flask import flash, redirect, url_for
from flask_login import current_user

from app import login_manager


def solo_admin(vista):
    """Decorador: solo deja pasar al usuario con rol 'admin' (el dueno).

    Uso (ponlo DEBAJO de @bp.route y de @login_required):

        @bp.route("/borrar")
        @login_required
        @solo_admin
        def borrar():
            ...
    """

    @wraps(vista)
    def envoltura(*args, **kwargs):
        if not current_user.is_authenticated:
            return login_manager.unauthorized()
        if not current_user.es_admin:
            flash("No tienes permiso para esto.", "danger")
            return redirect(url_for("inicio.index"))
        return vista(*args, **kwargs)

    return envoltura
