# Guía de despliegue en Render

Esta guía es para quien se encarga del despliegue (Anthoni). Render sube el proyecto a internet y le da un enlace público, que es el que se entrega en Moodle.

> Render cambia sus pantallas y planes de vez en cuando. Si algún nombre de botón no coincide, busca el equivalente y revisa la documentación oficial: https://render.com/docs/deploy-flask

## Antes de empezar

- Los cambios de esta guía (`requirements.txt`, `config.py`, `app/__init__.py`) ya deben estar en la rama `main` de GitHub.
- Ten a mano 3 cosas que vas a pegar en Render (se explican en el paso 4): una clave secreta larga, una clave para el dueño y una clave para el encargado. **No uses `admin123` ni `encargado123`**: el enlace es público.

## Paso 1. Crear la cuenta

Entra a https://render.com y crea la cuenta con tu GitHub (**Sign in with GitHub**). El plan gratis no pide tarjeta.

## Paso 2. Crear la base de datos (PostgreSQL)

> La base de datos gratis **dura 30 días**: después Render la borra. Por eso conviene crearla cerca del **14 de noviembre**, así llega hasta después de la entrega del 1 de diciembre. Anota la fecha en que la creas.

1. En el panel de Render: **New → PostgreSQL**.
2. Nombre: `colmado-db`. Plan: **Free**.
3. **Create Database** y espera a que quede lista.
4. En la página de la base de datos copia la **Internal Database URL** (es la que usa un servicio de Render en la misma región). Si el servicio no logra conectarse con ella, prueba con la **External Database URL**.

## Paso 3. Crear el servicio web

1. **New → Web Service** y conecta el repositorio `Inventario-colmado`.
2. Rama: `main`. Language: **Python 3**. Instance type: **Free**.
3. **Build Command:**
   ```
   pip install -r requirements.txt
   ```
4. **Start Command:**
   ```
   flask --app run init-db && gunicorn run:app
   ```
   Esto prepara las tablas en cada arranque (no borra nada, solo crea lo que falte) y luego arranca la app.

## Paso 4. Variables de entorno

En el servicio web, en **Environment**, agrega estas variables:

| Variable | Valor |
|----------|-------|
| `DATABASE_URL` | la URL que copiaste en el paso 2 |
| `SECRET_KEY` | una clave larga y aleatoria (ver abajo) |
| `ADMIN_PASSWORD` | la clave del usuario `admin` (el dueño) |
| `ENCARGADO_PASSWORD` | la clave del usuario `encargado` |
| `PYTHON_VERSION` | `3.11.9` (la versión con la que probamos) |

Para generar la `SECRET_KEY`, en tu terminal con el entorno activado:
```
python -c "import secrets; print(secrets.token_hex(32))"
```

Si Render no respeta `PYTHON_VERSION`, busca en su documentación la guía "Setting Your Python Version".

> El programa **se niega a arrancar** si faltan `SECRET_KEY`, `ADMIN_PASSWORD` o `ENCARGADO_PASSWORD` cuando hay `DATABASE_URL`. Es a propósito, para que nunca quede publicado con las claves de demostración.

## Paso 5. Desplegar y probar

1. Toca **Create Web Service** (o **Manual Deploy → Deploy latest commit**).
2. Mira la pestaña **Logs**. Al terminar debe decir algo como "Listo. Base de datos preparada".
3. Abre el enlace `https://....onrender.com` y entra con `admin` y la clave que pusiste en `ADMIN_PASSWORD`.

## Día a día

- Cada vez que se junte algo en `main`, Render vuelve a desplegar solo.
- Si algo falla, el primer lugar donde mirar es la pestaña **Logs**. Pega ahí el error cuando pidas ayuda.

## Cosas que hay que saber

- **El sitio se duerme** tras 15 minutos sin visitas y tarda cerca de un minuto en despertar. **Ábranlo unos minutos antes de exponer.**
- **Tablas nuevas:** si un módulo agrega una tabla, se crea sola en el siguiente arranque. **Pero si alguien cambia las columnas de una tabla que ya existe**, la base de Render no se entera. Avisen en el grupo antes de hacerlo; la solución sencilla es borrar la base y crearla de nuevo.
- **Claves de usuario:** `ADMIN_PASSWORD` y `ENCARGADO_PASSWORD` solo se usan cuando el usuario se crea por primera vez. Cambiarlas después en Render no cambia la clave de un usuario que ya existe.
- **Datos de ejemplo:** el arranque carga productos de demostración si la tabla de productos está vacía. Si el dueño borra todos los productos y el servicio se reinicia, vuelven a aparecer.
- **Fecha de vencimiento de la base:** la base gratis dura 30 días desde que se crea. Anota la fecha y ponle un recordatorio.
- **Prueba del 14 de noviembre:** hay que hacer un despliegue de prueba antes de esa fecha, aunque solo funcionen el inicio de sesión y los productos.
