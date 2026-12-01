"""MODULO: Punto de venta.

Igual que productos.py, este archivo esta terminado y comentado para que lo
uses de molde para los modulos de Fiado y Caja.

El flujo sale del diseno de Figma:

    1. GET  /ventas/              -> el usuario arma el carrito con los botones + y -
    2. Boton "Cobrar en efectivo" o "Fiado" -> pasos 2 y 3 (en la misma pagina)
    3. POST /ventas/registrar     -> el SERVIDOR valida y guarda la venta
    4. GET  /ventas/<id>/listo    -> pantalla "Venta registrada"

REGLA DE ORO: el navegador solo manda QUE productos y CUANTAS unidades.
El precio, el stock y el total se leen y se calculan SIEMPRE en el servidor,
desde la base de datos. Si confiaramos en lo que manda el navegador, cualquiera
podria cambiar el precio de un producto a RD$1 desde las herramientas del
navegador. Por eso aqui se vuelve a validar todo, aunque el JavaScript de la
pagina ya lo haya revisado.
"""

import json
from decimal import Decimal, InvalidOperation

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app import db
from app.modelos.cliente import Cliente
from app.modelos.producto import Producto
from app.modelos.venta import DetalleVenta, Venta
from app.utils import dinero
from app.rutas.caja import obtener_caja_abierta

bp = Blueprint("ventas", __name__, url_prefix="/ventas")


def _volver_con_error(mensaje):
    """Muestra un mensaje de error y regresa al punto de venta."""
    # rollback() suelta cualquier bloqueo de la base de datos que hayamos tomado
    db.session.rollback()
    flash(mensaje, "danger")
    return redirect(url_for("ventas.index"))


def _leer_carrito(texto):
    """Convierte el texto JSON del carrito en un diccionario {producto_id: cantidad}.

    El navegador manda algo como:  [{"id": 3, "cantidad": 2}, {"id": 7, "cantidad": 1}]
    Si algo no tiene sentido, lanza ValueError con un mensaje para el usuario.
    """
    mensaje_malo = "El carrito lleg\u00f3 da\u00f1ado. Intenta de nuevo."

    try:
        datos = json.loads(texto or "[]")
    except ValueError:
        raise ValueError(mensaje_malo)

    if not isinstance(datos, list) or not datos:
        raise ValueError("Agrega al menos un producto a la venta.")

    carrito = {}
    for item in datos:
        try:
            producto_id = item["id"]
            cantidad = item["cantidad"]
        except (KeyError, TypeError):
            raise ValueError(mensaje_malo)

        # Solo aceptamos numeros enteros (True/False tambien son int en Python)
        if not isinstance(producto_id, int) or isinstance(producto_id, bool):
            raise ValueError(mensaje_malo)
        if not isinstance(cantidad, int) or isinstance(cantidad, bool):
            raise ValueError(mensaje_malo)
        if cantidad <= 0:
            raise ValueError("Las cantidades deben ser mayores que cero.")

        # Si el mismo producto viene dos veces, se suman las cantidades
        carrito[producto_id] = carrito.get(producto_id, 0) + cantidad

    return carrito


@bp.route("/")
@login_required  # el dueno y el encargado pueden vender
def index():
    """Pantalla del punto de venta."""
    productos = Producto.query.filter_by(activo=True).order_by(Producto.nombre).all()
    clientes = Cliente.query.filter_by(activo=True).order_by(Cliente.nombre).all()

    # La deuda de cada cliente se muestra en el paso "Fiado"
    clientes_datos = [{"id": c.id, "nombre": c.nombre, "deuda": c.deuda} for c in clientes]

    # Solo mandamos al navegador lo necesario para MOSTRAR. El precio que se
    # cobra de verdad se vuelve a leer en el servidor (ver registrar).
    productos_datos = [
        {"id": p.id, "nombre": p.nombre, "categoria": p.categoria or "",
         "precio": float(p.precio), "stock": p.stock}
        for p in productos
        if p.stock > 0  # no se puede vender lo que no hay
    ]
    for c in clientes_datos:
        c["deuda"] = float(c["deuda"])

    return render_template("ventas/pos.html", productos=productos_datos, clientes=clientes_datos)


@bp.route("/registrar", methods=["POST"])
@login_required
def registrar():
    """Valida y guarda la venta. Es la parte mas importante del modulo."""
        # Verificar que exista una caja abierta antes de vender.
    caja = obtener_caja_abierta()

    if not caja:
        flash("No puedes registrar ventas porque no hay una caja abierta.", "warning")
        return redirect(url_for("caja.index"))

    # ---- 1. Metodo de pago -------------------------------------------------
    metodo = request.form.get("metodo", "")
    if metodo not in ("efectivo", "fiado"):
        return _volver_con_error("El m\u00e9todo de pago no es v\u00e1lido.")

    # ---- 2. Carrito --------------------------------------------------------
    try:
        carrito = _leer_carrito(request.form.get("carrito"))
    except ValueError as error:
        return _volver_con_error(str(error))

    # ---- 3. Buscar los productos en la base de datos -----------------------
    # with_for_update() bloquea esas filas mientras dure la venta. Asi, si dos
    # personas venden el ultimo producto al mismo tiempo, solo una lo logra.
    productos = (
        Producto.query.filter(Producto.id.in_(list(carrito)), Producto.activo.is_(True))
        .with_for_update()
        .all()
    )
    por_id = {p.id: p for p in productos}

    for producto_id, cantidad in carrito.items():
        producto = por_id.get(producto_id)
        if producto is None:
            return _volver_con_error("Uno de los productos ya no existe. Revisa el inventario.")
        if cantidad > producto.stock:
            return _volver_con_error(
                "Solo quedan %d unidades de %s." % (producto.stock, producto.nombre)
            )

    # ---- 4. El total lo calcula el SERVIDOR, con los precios de la base ----
    total = sum((por_id[i].precio * c for i, c in carrito.items()), Decimal("0"))

    # ---- 5. Validar segun el metodo de pago --------------------------------
    recibido = None
    cliente = None

    if metodo == "efectivo":
        try:
            recibido = Decimal(request.form.get("recibido", ""))
        except InvalidOperation:
            return _volver_con_error("Escribe cuanto efectivo recibiste.")
        # Decimal acepta textos como "NaN" o "Infinity": los rechazamos
        if not recibido.is_finite():
            return _volver_con_error("El efectivo recibido no es v\u00e1lido.")
        if recibido > Decimal("99999999.99"):
            return _volver_con_error("El efectivo recibido no es v\u00e1lido.")
        if recibido < total:
            return _volver_con_error(
                "El efectivo recibido es menor que el total (%s)." % dinero(total)
            )
    else:
        try:
            cliente_id = int(request.form.get("cliente_id", ""))
        except ValueError:
            return _volver_con_error("Elige a quien le vas a fiar la venta.")
        cliente = db.session.get(Cliente, cliente_id)
        if cliente is None or not cliente.activo:
            return _volver_con_error("El cliente elegido no existe.")

    # ---- 6. Guardar: la venta, sus productos y el nuevo stock --------------
    venta = Venta(
        usuario_id=current_user.id,
        cliente_id=cliente.id if cliente else None,
        total=total,
        metodo_pago=metodo,
        recibido=recibido,
    )
    db.session.add(venta)

    for producto_id, cantidad in carrito.items():
        producto = por_id[producto_id]
        venta.detalles.append(
            DetalleVenta(
                producto_id=producto.id,
                cantidad=cantidad,
                # precio y costo del momento (ver comentario en modelos/venta.py)
                precio_unitario=producto.precio,
                costo_unitario=producto.costo,
            )
        )
        producto.stock -= cantidad  # descontar del inventario

    # Todo se guarda junto: o se guarda la venta completa o no se guarda nada
    db.session.commit()

    # Redirigimos (en vez de mostrar la pagina directo) para que, si el usuario
    # recarga la pagina, NO se registre la venta dos veces.
    return redirect(url_for("ventas.listo", venta_id=venta.id))


@bp.route("/<int:venta_id>/listo")
@login_required
def listo(venta_id):
    """Pantalla 'Venta registrada'."""
    venta = db.get_or_404(Venta, venta_id)
    return render_template("ventas/listo.html", venta=venta)


# TODO (ideas para mejorar este modulo):
#  - Lista de las ventas del dia (historial) con su detalle
#  - Anular una venta (devolver el stock) solo para el dueno
#  - Cambiar la cantidad escribiendola, no solo con + y -
#  - Boton "Nuevo cliente" dentro del paso Fiado (se conecta con el modulo Clientes)
#  - Funcion novedosa: desglose de billetes para la devuelta
