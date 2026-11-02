"""MODULO: Punto de venta  (responsable: por asignar).

Este archivo es solo un esqueleto para que el menu funcione.
Reemplaza el contenido por tu modulo, siguiendo el patron de productos.py.
"""

from flask import Blueprint, render_template
from flask_login import login_required

bp = Blueprint("ventas", __name__, url_prefix="/ventas")


@bp.route("/")
@login_required
def index():
    return render_template(
        "en_construccion.html",
        titulo="Punto de venta",
        pendientes=[
            "Buscar productos y agregarlos a una venta",
            "Calcular el total y registrar el metodo de pago (efectivo o fiado)",
            "Descontar la cantidad vendida del stock del producto",
            "Tablas nuevas: ventas y detalle_venta (en app/modelos/venta.py)",
        ],
    )
