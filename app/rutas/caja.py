"""MODULO: Caja y resumen del dueno  (responsable: por asignar).

Este archivo es solo un esqueleto para que el menu funcione.
Reemplaza el contenido por tu modulo, siguiendo el patron de productos.py.
"""

from flask import Blueprint, render_template
from flask_login import login_required

bp = Blueprint("caja", __name__, url_prefix="/caja")


@bp.route("/")
@login_required
def index():
    return render_template(
        "en_construccion.html",
        titulo="Caja y resumen",
        pendientes=[
            "Apertura de caja con monto inicial y cierre con monto final",
            "Resumen del dia: total vendido, ganancia, productos mas vendidos",
            "Vista pensada para el celular del dueno",
            "Tabla nueva: caja (en app/modelos/caja.py)",
        ],
    )
