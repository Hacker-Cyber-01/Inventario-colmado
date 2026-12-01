
from decimal import Decimal, InvalidOperation
from datetime import timedelta

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required, current_user
from sqlalchemy import func

from app import db
from app.modelos.producto import Producto
from app.modelos.perdida_inventario import PerdidaInventario
from app.utils import solo_admin, ahora


bp = Blueprint("perdidas", __name__, url_prefix="/perdidas")


def obtener_resumen_perdidas(fecha_inicio, fecha_fin):
    """Calcula el valor y las unidades perdidas en un periodo."""

    resultado = (
        db.session.query(
            func.coalesce(
                func.sum(
                    PerdidaInventario.costo_unitario
                    * PerdidaInventario.cantidad
                ),
                0
            ),
            func.coalesce(
                func.sum(PerdidaInventario.cantidad),
                0
            )
        )
        .filter(
            PerdidaInventario.fecha >= fecha_inicio,
            PerdidaInventario.fecha < fecha_fin
        )
        .first()
    )

    return {
        "total": Decimal(str(resultado[0])),
        "unidades": int(resultado[1])
    }


def obtener_desglose_perdidas(fecha_inicio, fecha_fin):
    """Calcula el valor y las unidades perdidas por cada motivo."""

    motivos = {
        "vencido": {"total": Decimal("0"), "unidades": 0},
        "dañado": {"total": Decimal("0"), "unidades": 0},
        "perdido": {"total": Decimal("0"), "unidades": 0},
        "otro": {"total": Decimal("0"), "unidades": 0}
    }

    resultados = (
        db.session.query(
            PerdidaInventario.motivo,
            func.sum(
                PerdidaInventario.costo_unitario
                * PerdidaInventario.cantidad
            ),
            func.sum(PerdidaInventario.cantidad)
        )
        .filter(
            PerdidaInventario.fecha >= fecha_inicio,
            PerdidaInventario.fecha < fecha_fin
        )
        .group_by(PerdidaInventario.motivo)
        .all()
    )

    for motivo, total, unidades in resultados:
        if motivo in motivos:
            motivos[motivo] = {
                "total": Decimal(str(total or 0)),
                "unidades": int(unidades or 0)
            }

    return motivos


@bp.route("/")
@login_required
@solo_admin
def index():
    """Muestra el formulario, historial y resumen de pérdidas."""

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

    fecha_actual = ahora()

    inicio_dia = fecha_actual.replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    fin_dia = inicio_dia + timedelta(days=1)

    inicio_mes = inicio_dia.replace(day=1)
    fin_mes = (inicio_mes + timedelta(days=32)).replace(day=1)

    resumen_dia = obtener_resumen_perdidas(inicio_dia, fin_dia)
    resumen_mes = obtener_resumen_perdidas(inicio_mes, fin_mes)

    desglose_mes = obtener_desglose_perdidas(inicio_mes, fin_mes)

    return render_template(
        "perdidas/index.html",
        productos=productos,
        perdidas=perdidas,
        resumen_dia=resumen_dia,
        resumen_mes=resumen_mes,
        desglose_mes=desglose_mes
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

