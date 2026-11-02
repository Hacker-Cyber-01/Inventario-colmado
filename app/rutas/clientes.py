"""MODULO: Clientes y fiado  (responsable: por asignar).

Este archivo es solo un esqueleto para que el menu funcione.
Reemplaza el contenido por tu modulo, siguiendo el patron de productos.py.
"""

from flask import Blueprint, render_template
from flask_login import login_required

bp = Blueprint("clientes", __name__, url_prefix="/clientes")


@bp.route("/")
@login_required
def index():
    return render_template(
        "en_construccion.html",
        titulo="Clientes y fiado",
        pendientes=[
            "Lista de clientes con su deuda actual",
            "Registrar abonos (pagos parciales) a lo que deben",
            "Historial de compras a fiado por cliente",
            "Tablas nuevas: clientes y pagos_fiado (en app/modelos/cliente.py)",
        ],
    )
