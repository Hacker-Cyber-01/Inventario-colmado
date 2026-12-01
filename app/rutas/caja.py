
"""MODULO: Caja y resumen del dueno."""

from decimal import Decimal, InvalidOperation

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from sqlalchemy import func

from app import db
from app.utils import ahora, solo_admin
from app.modelos.caja import Caja
from app.modelos.movimiento_caja import MovimientoCaja
from app.modelos.cliente import PagoFiado
from datetime import date, datetime, time, timedelta

from app.modelos.venta import Venta, DetalleVenta
from app.modelos.perdida_inventario import PerdidaInventario


bp = Blueprint("caja", __name__, url_prefix="/caja")

MONTO_MAXIMO = Decimal("99999999.99")  # lo maximo que cabe en Numeric(10, 2)


def convertir_decimal(valor):
    """Convierte un valor recibido en un Decimal válido."""
    try:
        monto = Decimal(str(valor).strip().replace(",", "."))
        if not monto.is_finite():
            return None
        # Un monto absurdo (como 1e999) no cabe en la base de datos (Numeric 10,2)
        if abs(monto) > MONTO_MAXIMO:
            return None
        return monto
    except (InvalidOperation, ValueError, TypeError):
        return None


def obtener_totales(caja, fecha_fin=None):
    """Calcula ventas, abonos, ingresos y egresos de una caja."""

    if fecha_fin is None:
        fecha_fin = ahora()

    ventas = (
        db.session.query(func.coalesce(func.sum(Venta.total), 0))
        .filter(
            Venta.metodo_pago == "efectivo",
            Venta.fecha >= caja.fecha_apertura,
            Venta.fecha < fecha_fin
        )
        .scalar()
    )

    abonos = (
        db.session.query(func.coalesce(func.sum(PagoFiado.monto), 0))
        .filter(
            PagoFiado.fecha >= caja.fecha_apertura,
            PagoFiado.fecha < fecha_fin
        )
        .scalar()
    )

    ingresos = (
        db.session.query(func.coalesce(func.sum(MovimientoCaja.monto), 0))
        .filter(
            MovimientoCaja.caja_id == caja.id,
            MovimientoCaja.tipo == "INGRESO"
        )
        .scalar()
    )

    egresos = (
        db.session.query(func.coalesce(func.sum(MovimientoCaja.monto), 0))
        .filter(
            MovimientoCaja.caja_id == caja.id,
            MovimientoCaja.tipo == "EGRESO"
        )
        .scalar()
    )

    ventas = Decimal(str(ventas))
    abonos = Decimal(str(abonos))
    ingresos = Decimal(str(ingresos))
    egresos = Decimal(str(egresos))

    esperado = (
        Decimal(str(caja.monto_inicial))
        + ventas
        + abonos
        + ingresos
        - egresos
    )

    return {
        "ventas": ventas,
        "abonos": abonos,
        "ingresos": ingresos,
        "egresos": egresos,
        "esperado": esperado
    }


def obtener_caja_abierta():
    """Devuelve la caja abierta, si existe."""
    return Caja.query.filter_by(fecha_cierre=None).first()

def obtener_resumen_periodo(fecha_inicio, fecha_fin):
    """Calcula ventas, costos, ganancias, pérdidas y movimientos de un periodo."""

    ventas = (
        db.session.query(func.coalesce(func.sum(Venta.total), 0))
        .filter(
            Venta.fecha >= fecha_inicio,
            Venta.fecha < fecha_fin
        )
        .scalar()
    )

    costo_ventas = (
        db.session.query(
            func.coalesce(
                func.sum(DetalleVenta.costo_unitario * DetalleVenta.cantidad),
                0
            )
        )
        .join(Venta, DetalleVenta.venta_id == Venta.id)
        .filter(
            Venta.fecha >= fecha_inicio,
            Venta.fecha < fecha_fin
        )
        .scalar()
    )

    ganancia_bruta = (
        db.session.query(
            func.coalesce(
                func.sum(
                    (DetalleVenta.precio_unitario - DetalleVenta.costo_unitario)
                    * DetalleVenta.cantidad
                ),
                0
            )
        )
        .join(Venta, DetalleVenta.venta_id == Venta.id)
        .filter(
            Venta.fecha >= fecha_inicio,
            Venta.fecha < fecha_fin
        )
        .scalar()
    )

    perdidas = (
        db.session.query(
            func.coalesce(
                func.sum(
                    PerdidaInventario.costo_unitario
                    * PerdidaInventario.cantidad
                ),
                0
            )
        )
        .filter(
            PerdidaInventario.fecha >= fecha_inicio,
            PerdidaInventario.fecha < fecha_fin
        )
        .scalar()
    )

    ingresos = (
        db.session.query(func.coalesce(func.sum(MovimientoCaja.monto), 0))
        .filter(
            MovimientoCaja.tipo == "INGRESO",
            MovimientoCaja.fecha >= fecha_inicio,
            MovimientoCaja.fecha < fecha_fin
        )
        .scalar()
    )

    egresos = (
        db.session.query(func.coalesce(func.sum(MovimientoCaja.monto), 0))
        .filter(
            MovimientoCaja.tipo == "EGRESO",
            MovimientoCaja.fecha >= fecha_inicio,
            MovimientoCaja.fecha < fecha_fin
        )
        .scalar()
    )

    ventas = Decimal(str(ventas))
    costo_ventas = Decimal(str(costo_ventas))
    ganancia_bruta = Decimal(str(ganancia_bruta))
    perdidas = Decimal(str(perdidas))
    ingresos = Decimal(str(ingresos))
    egresos = Decimal(str(egresos))

    return {
        "ventas": ventas,
        "costo_ventas": costo_ventas,
        "ganancia_bruta": ganancia_bruta,
        "perdidas": perdidas,
        "resultado_tras_perdidas": ganancia_bruta - perdidas,
        "ingresos": ingresos,
        "egresos": egresos
    }

@bp.route("/")
@login_required
def index():
    """Pantalla principal de caja."""

    caja = obtener_caja_abierta()
    totales = obtener_totales(caja) if caja else None

    movimientos = []

    if caja:
        movimientos = (
            MovimientoCaja.query
            .filter_by(caja_id=caja.id)
            .order_by(MovimientoCaja.fecha.desc())
            .all()
        )

    return render_template(
        "caja/index.html",
        caja=caja,
        totales=totales,
        movimientos=movimientos
    )


@bp.route("/abrir", methods=["POST"])
@login_required
def abrir():
    """Abre una nueva caja."""

    if obtener_caja_abierta():
        flash("Ya existe una caja abierta.", "warning")
        return redirect(url_for("caja.index"))

    monto = convertir_decimal(request.form.get("monto_inicial"))

    if monto is None or monto < 0:
        flash("Introduce un monto inicial válido.", "danger")
        return redirect(url_for("caja.index"))

    caja = Caja(
        usuario_id=current_user.id,
        monto_inicial=monto
    )

    try:
        db.session.add(caja)
        db.session.commit()
        flash("La caja se abrió correctamente.", "success")
    except Exception:
        db.session.rollback()
        flash("No se pudo abrir la caja. Inténtalo nuevamente.", "danger")

    return redirect(url_for("caja.index"))


@bp.route("/movimiento", methods=["POST"])
@login_required
def movimiento():
    """Registra un ingreso o egreso manual."""

    caja = obtener_caja_abierta()

    if not caja:
        flash("No hay ninguna caja abierta.", "warning")
        return redirect(url_for("caja.index"))

    tipo = request.form.get("tipo", "").strip().upper()
    concepto = request.form.get("concepto", "").strip()
    monto = convertir_decimal(request.form.get("monto"))

    if tipo not in ("INGRESO", "EGRESO"):
        flash("Selecciona un tipo de movimiento válido.", "danger")
        return redirect(url_for("caja.index"))

    if not concepto or len(concepto) > 200:
        flash("Escribe un concepto válido (máximo 200 caracteres).", "danger")
        return redirect(url_for("caja.index"))

    if monto is None or monto <= 0:
        flash("El monto debe ser mayor que cero.", "danger")
        return redirect(url_for("caja.index"))

    nuevo_movimiento = MovimientoCaja(
        caja_id=caja.id,
        usuario_id=current_user.id,
        tipo=tipo,
        concepto=concepto,
        monto=monto
    )

    try:
        db.session.add(nuevo_movimiento)
        db.session.commit()
        flash("Movimiento registrado correctamente.", "success")
    except Exception:
        db.session.rollback()
        flash("No se pudo registrar el movimiento.", "danger")

    return redirect(url_for("caja.index"))


@bp.route("/cerrar", methods=["POST"])
@login_required
def cerrar():
    """Cierra la caja y calcula la diferencia."""

    caja = obtener_caja_abierta()

    if not caja:
        flash("No hay ninguna caja abierta para cerrar.", "warning")
        return redirect(url_for("caja.index"))

    contado = convertir_decimal(request.form.get("monto_contado"))
    nota = request.form.get("nota", "").strip()

    if contado is None or contado < 0:
        flash("Introduce el dinero contado correctamente.", "danger")
        return redirect(url_for("caja.index"))

    if len(nota) > 200:
        flash("La nota no puede superar los 200 caracteres.", "danger")
        return redirect(url_for("caja.index"))

    fecha_cierre = ahora()
    totales = obtener_totales(caja, fecha_cierre)

    diferencia = contado - totales["esperado"]

    if diferencia != 0 and not nota:
        flash("Debes explicar el sobrante o faltante de caja.", "warning")
        return redirect(url_for("caja.index"))

    caja.fecha_cierre = fecha_cierre
    caja.monto_esperado = totales["esperado"]
    caja.monto_contado = contado
    caja.diferencia = diferencia
    caja.nota = nota or None

    try:
        db.session.commit()
        flash("La caja se cerró correctamente.", "success")
        return redirect(url_for("caja.detalle", caja_id=caja.id))
    except Exception:
        db.session.rollback()
        flash("No se pudo cerrar la caja.", "danger")
        return redirect(url_for("caja.index"))



@bp.route("/historial")
@login_required
@solo_admin
def historial():
    """Historial general de cajas y resumen financiero del dueño."""

    fecha_actual = ahora()

    # Inicio y final del día actual.
    inicio_dia = fecha_actual.replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    fin_dia = inicio_dia + timedelta(days=1)

    # Inicio y final del mes actual.
    inicio_mes = inicio_dia.replace(day=1)
    fin_mes = (inicio_mes + timedelta(days=32)).replace(day=1)

    # Resúmenes de hoy y del mes.
    resumen_dia = obtener_resumen_periodo(inicio_dia, fin_dia)
    resumen_mes = obtener_resumen_periodo(inicio_mes, fin_mes)

    # Leer las fechas seleccionadas.
    fecha_desde_texto = request.args.get("fecha_desde", "").strip()
    fecha_hasta_texto = request.args.get("fecha_hasta", "").strip()

    try:
        fecha_desde = (
            date.fromisoformat(fecha_desde_texto)
            if fecha_desde_texto
            else inicio_mes.date()
        )

        fecha_hasta = (
            date.fromisoformat(fecha_hasta_texto)
            if fecha_hasta_texto
            else (fin_mes - timedelta(days=1)).date()
        )

        if fecha_desde > fecha_hasta:
            raise ValueError

    except ValueError:
        flash("Selecciona un rango de fechas válido.", "danger")
        return redirect(url_for("caja.historial"))

    inicio_periodo = datetime.combine(fecha_desde, time.min)
    fin_periodo = datetime.combine(
        fecha_hasta + timedelta(days=1),
        time.min
    )

    # Resumen financiero del período seleccionado.
    resumen_periodo = obtener_resumen_periodo(
        inicio_periodo,
        fin_periodo
    )

    # Cajas abiertas durante el período seleccionado.
    cajas = (
        Caja.query
        .filter(
            Caja.fecha_apertura >= inicio_periodo,
            Caja.fecha_apertura < fin_periodo
        )
        .order_by(Caja.fecha_apertura.desc())
        .all()
    )

    return render_template(
        "caja/historial.html",
        cajas=cajas,
        resumen_dia=resumen_dia,
        resumen_mes=resumen_mes,
        resumen_periodo=resumen_periodo,
        fecha_actual=fecha_actual,
        fecha_desde=fecha_desde.isoformat(),
        fecha_hasta=fecha_hasta.isoformat()
    )


@bp.route("/<int:caja_id>")
@login_required
def detalle(caja_id):
    """Reporte individual de una caja."""

    caja = Caja.query.get_or_404(caja_id)

    if not current_user.es_admin and caja.usuario_id != current_user.id:
        flash("No tienes permiso para consultar esta caja.", "danger")
        return redirect(url_for("caja.index"))

    fecha_fin = caja.fecha_cierre or ahora()
    totales = obtener_totales(caja, fecha_fin)

    movimientos = (
        MovimientoCaja.query
        .filter_by(caja_id=caja.id)
        .order_by(MovimientoCaja.fecha.asc())
        .all()
    )

    # Buscar todas las ventas realizadas durante esta caja.
    ventas = (
        Venta.query
        .filter(
            Venta.fecha >= caja.fecha_apertura,
            Venta.fecha < fecha_fin
        )
        .order_by(Venta.fecha.asc(), Venta.id.asc())
        .all()
    )

    return render_template(
        "caja/detalle.html",
        caja=caja,
        totales=totales,
        movimientos=movimientos,
        ventas=ventas
    )
