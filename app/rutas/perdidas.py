
from decimal import Decimal, InvalidOperation

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required, current_user

from app import db
from app.modelos.producto import Producto
from app.modelos.perdida_inventario import PerdidaInventario
from app.utils import solo_admin


bp = Blueprint("perdidas", __name__, url_prefix="/perdidas")


@bp.route("/")
@login_required
@solo_admin
def index():
    """Muestra el formulario y el historial de pérdidas."""

    productos = (
        Producto.query
        .filter_by(activo=True)
        .order_by(Producto.nombre)
        .all()
    )

    perdidas = (
        PerdidaInventario.query
        .order_by(PerdidaInventario.fecha.desc())
        .all()
    )

    return render_template(
        "perdidas/index.html",
        productos=productos,
        perdidas=perdidas
    )


@bp.route("/registrar", methods=["POST"])
@login_required
@solo_admin
def registrar():
    """Registra una pérdida y descuenta las unidades del inventario."""

    try:
        producto_id = int(request.form.get("producto_id") or 0)
        cantidad = int(request.form.get("cantidad") or 0)
        producto = db.get_or_404(Producto, producto_id)

        motivo = request.form.get("motivo", "").strip().lower()
        descripcion = request.form.get("descripcion", "").strip()

        motivos_validos = ["vencido", "dañado", "perdido", "otro"]

        if motivo not in motivos_validos:
            flash("Selecciona un motivo válido.", "danger")
            return redirect(url_for("perdidas.index"))

        if cantidad <= 0:
            flash("La cantidad debe ser mayor que cero.", "danger")
            return redirect(url_for("perdidas.index"))

        if cantidad > producto.stock:
            flash(
                f"No hay suficiente inventario. Stock disponible: {producto.stock}.",
                "danger"
            )
            return redirect(url_for("perdidas.index"))

        costo_unitario = Decimal(str(producto.costo))

        perdida = PerdidaInventario(
            producto_id=producto.id,
            usuario_id=current_user.id,
            cantidad=cantidad,
            costo_unitario=costo_unitario,
            motivo=motivo,
            descripcion=descripcion or None
        )

        producto.stock -= cantidad

        db.session.add(perdida)
        db.session.commit()

        flash(
            f"Pérdida registrada. Se descontaron {cantidad} unidades de {producto.nombre}.",
            "success"
        )

    except (ValueError, InvalidOperation):
        db.session.rollback()
        flash("Verifica los datos introducidos.", "danger")

    return redirect(url_for("perdidas.index"))
