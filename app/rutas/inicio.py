from flask import Blueprint, render_template
from flask_login import login_required

from app.modelos.producto import Producto

bp = Blueprint("inicio", __name__)


@bp.route("/")
@login_required
def index():
    """Pagina principal: un resumen rapido y las alertas de stock bajo."""
    total = Producto.query.filter_by(activo=True).count()

    # Productos activos cuyo stock esta en o por debajo del minimo
    bajos = (
        Producto.query.filter(Producto.activo.is_(True))
        .filter(Producto.stock <= Producto.stock_minimo)
        .order_by(Producto.stock)
        .all()
    )

    return render_template("inicio.html", total=total, bajos=bajos)
