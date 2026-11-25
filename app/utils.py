import unicodedata
from urllib.parse import quote
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from functools import wraps

from flask import flash, redirect, url_for
from flask_login import current_user

from app import login_manager

# Republica Dominicana esta en UTC-4 todo el ano (no cambia la hora en verano)
ZONA_RD = timezone(timedelta(hours=-4))


def ahora():
    """Fecha y hora actual de Republica Dominicana.

    El servidor (Render) trabaja en hora UTC. Si usaramos datetime.now() las
    ventas saldrian con 4 horas de diferencia. Usa SIEMPRE esta funcion para
    guardar fechas en la base de datos.
    """
    return datetime.now(ZONA_RD).replace(tzinfo=None)


def dinero(valor):
    """Da formato de dinero: 150 -> RD$150, 1350.5 -> RD$1,350.50

    Tambien se usa en las plantillas como filtro:  {{ venta.total|dinero }}
    """
    if valor is None:
        return ""
    valor = Decimal(str(valor))
    if valor == valor.to_integral_value():
        return "RD${:,.0f}".format(valor)
    return "RD${:,.2f}".format(valor)


def solo_admin(vista):
    """Decorador: solo deja pasar al usuario con rol 'admin' (el dueno).

    Uso (ponlo DEBAJO de @bp.route y de @login_required):

        @bp.route("/borrar")
        @login_required
        @solo_admin
        def borrar():
            ...
    """

    @wraps(vista)
    def envoltura(*args, **kwargs):
        if not current_user.is_authenticated:
            return login_manager.unauthorized()
        if not current_user.es_admin:
            flash("No tienes permiso para esto.", "danger")
            return redirect(url_for("inicio.index"))
        return vista(*args, **kwargs)

    return envoltura


def sin_acentos(texto):
    """'Jos\u00e9' -> 'jose'. Sirve para buscar sin importar tildes ni mayusculas."""
    normal = unicodedata.normalize("NFD", texto or "")
    return "".join(c for c in normal if not unicodedata.combining(c)).lower()


# Codigos de area de Republica Dominicana
AREAS_RD = ("809", "829", "849")


def enlace_cobro(nombre, telefono, deuda):
    """Arma el enlace de WhatsApp para cobrarle a un cliente. FUNCION NOVEDOSA.

    Devuelve algo como  https://wa.me/18095550142?text=Hola%20Maria...
    Al abrirlo, WhatsApp ya trae el mensaje escrito; solo hay que enviarlo.

    Devuelve None si el telefono no sirve (vacio o con formato raro).
    Acepta 809-555-0142, (809) 555 0142, 8095550142, +1 809 555 0142...
    """
    digitos = "".join(c for c in (telefono or "") if c.isdigit())
    if len(digitos) == 10:
        digitos = "1" + digitos  # WhatsApp necesita el codigo de pais (1)
    if len(digitos) != 11 or not digitos.startswith("1") or digitos[1:4] not in AREAS_RD:
        return None

    primer_nombre = (nombre or "").split(" ")[0]
    mensaje = (
        "Hola %s, te saludamos de Mi Colmado. Tu balance pendiente es de %s. "
        "Cuando puedas pasar a abonar, te lo agradecemos. \u00a1Gracias!"
    ) % (primer_nombre, dinero(deuda))
    return "https://wa.me/%s?text=%s" % (digitos, quote(mensaje))
