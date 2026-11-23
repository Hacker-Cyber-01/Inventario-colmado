"""MODULO: Clientes y fiado.

Que hace:
    - Lista de clientes con su deuda actual (con buscador)
    - Crear clientes nuevos
    - Registrar abonos (pagos parciales) a lo que deben
    - Historial de compras a fiado y de abonos por cliente
    - Editar / eliminar clientes (solo el dueno)

La deuda NO se guarda en la tabla: se calcula siempre en el modelo
(ver Cliente.deuda): ventas a fiado - abonos.
"""

from decimal import Decimal, InvalidOperation

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import func

from app import db
from app.modelos.cliente import Cliente, PagoFiado
from app.modelos.venta import Venta
from app.utils import dinero, sin_acentos, solo_admin

bp = Blueprint("clientes", __name__, url_prefix="/clientes")

CENTAVOS = Decimal("0.01")
MONTO_MAXIMO = Decimal("99999999.99")  # lo maximo que cabe en Numeric(10, 2)


def _deudas_por_cliente():
    """Devuelve {cliente_id: deuda} para TODOS los clientes con 2 consultas.

    Es lo mismo que Cliente.deuda, pero en bloque: asi la lista no hace
    2 consultas por cada cliente.
    """
    fiado = dict(
        db.session.query(Venta.cliente_id, func.sum(Venta.total))
        .filter(Venta.metodo_pago == "fiado", Venta.cliente_id.isnot(None))
        .group_by(Venta.cliente_id)
        .all()
    )
    abonos = dict(
        db.session.query(PagoFiado.cliente_id, func.sum(PagoFiado.monto))
        .group_by(PagoFiado.cliente_id)
        .all()
    )
    ids = set(fiado) | set(abonos)
    return {
        i: Decimal(str(fiado.get(i) or 0)) - Decimal(str(abonos.get(i) or 0))
        for i in ids
    }


def _leer_cliente():
    """Lee y valida el formulario de cliente. Devuelve (datos, errores)."""
    nombre = request.form.get("nombre", "").strip()
    telefono = request.form.get("telefono", "").strip()
    errores = []

    if not nombre:
        errores.append("El nombre es obligatorio.")
    if len(nombre) > 100:
        errores.append("El nombre es muy largo (máximo 100 letras).")
    if len(telefono) > 20:
        errores.append("El teléfono es muy largo (máximo 20 caracteres).")

    return {"nombre": nombre, "telefono": telefono or None}, errores


@bp.route("/")
@login_required
def index():
    """Lista de clientes con su deuda actual."""
    texto = request.args.get("q", "").strip()
    solo_deuda = request.args.get("deuda") == "1"

    clientes = Cliente.query.filter_by(activo=True).order_by(Cliente.nombre).all()
    if texto:
        # Se filtra en Python para que "jose" encuentre "Jos\u00e9" (SQL no ignora tildes)
        buscado = sin_acentos(texto)
        clientes = [c for c in clientes if buscado in sin_acentos(c.nombre)]

    deudas = _deudas_por_cliente()
    filas = [(c, deudas.get(c.id, Decimal("0"))) for c in clientes]
    if solo_deuda:
        filas = [(c, d) for c, d in filas if d > 0]
        # Los que mas deben, primero
        filas.sort(key=lambda fila: fila[1], reverse=True)

    # Total por cobrar de lo que se esta mostrando
    total_por_cobrar = sum((d for _, d in filas if d > 0), Decimal("0"))

    return render_template(
        "clientes/lista.html",
        filas=filas,
        q=texto,
        solo_deuda=solo_deuda,
        total_por_cobrar=total_por_cobrar,
    )


@bp.route("/nuevo", methods=["GET", "POST"])
@login_required  # el encargado tambien puede registrar clientes nuevos
def nuevo():
    if request.method == "POST":
        datos, errores = _leer_cliente()
        if errores:
            for e in errores:
                flash(e, "danger")
            return render_template("clientes/form.html", cliente=None, datos=datos)

        cliente = Cliente(**datos)
        db.session.add(cliente)
        db.session.commit()
        flash("Cliente guardado.", "success")
        return redirect(url_for("clientes.detalle", cliente_id=cliente.id))

    return render_template("clientes/form.html", cliente=None, datos=None)


@bp.route("/<int:cliente_id>")
@login_required
def detalle(cliente_id):
    """Ficha del cliente: deuda, formulario de abono e historial."""
    cliente = db.get_or_404(Cliente, cliente_id)
    if not cliente.activo:
        flash("Ese cliente fue eliminado.", "warning")
        return redirect(url_for("clientes.index"))

    compras = (
        Venta.query.filter_by(cliente_id=cliente.id, metodo_pago="fiado")
        .order_by(Venta.fecha.desc(), Venta.id.desc())
        .all()
    )
    abonos = (
        PagoFiado.query.filter_by(cliente_id=cliente.id)
        .order_by(PagoFiado.fecha.desc(), PagoFiado.id.desc())
        .all()
    )
    return render_template(
        "clientes/detalle.html",
        cliente=cliente,
        deuda=cliente.deuda,
        compras=compras,
        abonos=abonos,
    )


@bp.route("/<int:cliente_id>/abonar", methods=["POST"])
@login_required
def abonar(cliente_id):
    """Registra un abono (pago parcial o total) a la deuda del cliente."""
    cliente = db.get_or_404(Cliente, cliente_id)
    destino = redirect(url_for("clientes.detalle", cliente_id=cliente.id))

    # ---- Validar el monto (Decimal, nunca float, para no tener errores de centavos)
    try:
        monto = Decimal(request.form.get("monto", "").strip())
    except InvalidOperation:
        flash("Escribe un monto válido.", "danger")
        return destino

    # Decimal acepta textos como "NaN" o "Infinity": los rechazamos
    if not monto.is_finite():
        flash("Escribe un monto válido.", "danger")
        return destino

    # Un monto absurdo como 1e999 haria fallar quantize() (y no cabe en la base)
    if monto > MONTO_MAXIMO:
        flash("Escribe un monto válido.", "danger")
        return destino

    monto = monto.quantize(CENTAVOS)
    if monto <= 0:
        flash("El abono debe ser mayor que cero.", "danger")
        return destino

    # ---- No se puede abonar mas de lo que debe
    deuda = cliente.deuda
    if deuda <= 0:
        flash("%s no tiene deuda pendiente." % cliente.nombre, "info")
        return destino
    if monto > deuda:
        flash(
            "El abono (%s) es mayor que la deuda (%s)." % (dinero(monto), dinero(deuda)),
            "danger",
        )
        return destino

    # ---- Guardar
    nota = request.form.get("nota", "").strip()[:200]
    db.session.add(
        PagoFiado(
            cliente_id=cliente.id,
            usuario_id=current_user.id,
            monto=monto,
            nota=nota or None,
        )
    )
    db.session.commit()

    flash(
        "Abono de %s registrado. %s"
        % (
            dinero(monto),
            "¡Ya no debe nada!" if monto == deuda else "Ahora debe %s." % dinero(deuda - monto),
        ),
        "success",
    )
    return destino


@bp.route("/<int:cliente_id>/editar", methods=["GET", "POST"])
@login_required
@solo_admin
def editar(cliente_id):
    cliente = db.get_or_404(Cliente, cliente_id)

    if request.method == "POST":
        datos, errores = _leer_cliente()
        if errores:
            for e in errores:
                flash(e, "danger")
            return render_template("clientes/form.html", cliente=cliente, datos=datos)

        for campo, valor in datos.items():
            setattr(cliente, campo, valor)
        db.session.commit()
        flash("Cambios guardados.", "success")
        return redirect(url_for("clientes.detalle", cliente_id=cliente.id))

    return render_template("clientes/form.html", cliente=cliente, datos=None)


@bp.route("/<int:cliente_id>/eliminar", methods=["POST"])
@login_required
@solo_admin
def eliminar(cliente_id):
    """No se borra de verdad: se marca como inactivo (borrado suave).

    Si todavia debe plata NO se deja eliminar, para no perder esa deuda de vista.
    """
    cliente = db.get_or_404(Cliente, cliente_id)

    if cliente.deuda > 0:
        flash(
            "No puedes eliminar a %s: todavía debe %s." % (cliente.nombre, dinero(cliente.deuda)),
            "danger",
        )
        return redirect(url_for("clientes.detalle", cliente_id=cliente.id))

    cliente.activo = False
    db.session.commit()
    flash("Cliente eliminado.", "info")
    return redirect(url_for("clientes.index"))
