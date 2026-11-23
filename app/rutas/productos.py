"""MODULO DE EJEMPLO: Productos e inventario.

Este archivo esta terminado y comentado para que lo uses de molde.
Tu modulo debe seguir el mismo patron:

    1. Un modelo (tabla) en app/modelos/
    2. Un archivo de rutas (este tipo de archivo) en app/rutas/
    3. Plantillas HTML en app/templates/<tu_modulo>/
    4. Registrar el blueprint en app/__init__.py (ya esta hecho para los 6)
"""

from decimal import Decimal, InvalidOperation

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required

from app import db
from app.modelos.producto import Producto
from app.utils import sin_acentos, solo_admin

# url_prefix: todas las rutas de este archivo empiezan con /productos
bp = Blueprint("productos", __name__, url_prefix="/productos")


def _leer_formulario():
    """Lee y valida los datos del formulario.

    Devuelve (datos, errores). Si 'errores' trae algo, no se guarda.
    """
    f = request.form
    errores = []

    nombre = f.get("nombre", "").strip()
    categoria = f.get("categoria", "").strip() or "General"
    if not nombre:
        errores.append("El nombre es obligatorio.")

    # Dinero: usamos Decimal (no float) para no tener errores de centavos
    try:
        precio = Decimal(f.get("precio") or "0")
        costo = Decimal(f.get("costo") or "0")
    except InvalidOperation:
        errores.append("El precio y el costo deben ser numeros.")
        precio = costo = Decimal("0")

    try:
        stock = int(f.get("stock") or 0)
        stock_minimo = int(f.get("stock_minimo") or 0)
    except ValueError:
        errores.append("El stock y el stock minimo deben ser numeros enteros.")
        stock = stock_minimo = 0

    if min(precio, costo) < 0 or min(stock, stock_minimo) < 0:
        errores.append("No se permiten valores negativos.")

    datos = {
        "nombre": nombre,
        "categoria": categoria,
        "precio": precio,
        "costo": costo,
        "stock": stock,
        "stock_minimo": stock_minimo,
    }
    return datos, errores


@bp.route("/")
@login_required  # cualquier usuario con sesion puede ver la lista
def lista():
    """Lista de productos con buscador y filtro de stock bajo."""
    texto = request.args.get("q", "").strip()
    solo_bajos = request.args.get("bajos") == "1"

    consulta = Producto.query.filter_by(activo=True)
    if solo_bajos:
        consulta = consulta.filter(Producto.stock <= Producto.stock_minimo)

    productos = consulta.order_by(Producto.nombre).all()
    if texto:
        # Se filtra en Python para que "cafe" encuentre "Caf\u00e9" (SQL no ignora tildes)
        buscado = sin_acentos(texto)
        productos = [p for p in productos if buscado in sin_acentos(p.nombre)]
    return render_template(
        "productos/lista.html", productos=productos, q=texto, solo_bajos=solo_bajos
    )


@bp.route("/nuevo", methods=["GET", "POST"])
@login_required
@solo_admin  # solo el dueno crea productos
def nuevo():
    if request.method == "POST":
        datos, errores = _leer_formulario()
        if errores:
            for e in errores:
                flash(e, "danger")
            # Devolvemos el formulario con lo que escribio para no perderlo
            return render_template("productos/form.html", producto=None, datos=datos)

        db.session.add(Producto(**datos))
        db.session.commit()
        flash("Producto guardado.", "success")
        return redirect(url_for("productos.lista"))

    return render_template("productos/form.html", producto=None, datos=None)


@bp.route("/<int:producto_id>/editar", methods=["GET", "POST"])
@login_required
@solo_admin
def editar(producto_id):
    # get_or_404: si el id no existe, muestra error 404 en vez de romperse
    producto = db.get_or_404(Producto, producto_id)

    if request.method == "POST":
        datos, errores = _leer_formulario()
        if errores:
            for e in errores:
                flash(e, "danger")
            return render_template("productos/form.html", producto=producto, datos=datos)

        for campo, valor in datos.items():
            setattr(producto, campo, valor)
        db.session.commit()
        flash("Cambios guardados.", "success")
        return redirect(url_for("productos.lista"))

    return render_template("productos/form.html", producto=producto, datos=None)


@bp.route("/<int:producto_id>/eliminar", methods=["POST"])
@login_required
@solo_admin
def eliminar(producto_id):
    """No se borra de verdad: se marca como inactivo (borrado suave)."""
    producto = db.get_or_404(Producto, producto_id)
    producto.activo = False
    db.session.commit()
    flash("Producto eliminado.", "info")
    return redirect(url_for("productos.lista"))


# TODO (ideas para mejorar este modulo):
#  - Boton para "agregar stock" cuando llega mercancia
#  - Filtro por categoria
#  - Paginacion si hay muchos productos
