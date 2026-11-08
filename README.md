# Mi Colmado · Inventario y ventas

Proyecto final de **Interacción Humano-Computadora (SOF-106, ITSC)**.
Sistema web para que un colmado controle su inventario, ventas, fiado y caja, pensado también para verse desde el celular del dueño.

**Tecnología:** Python + Flask, Bootstrap 5, SQLite (en desarrollo).

---

## 1. Cómo correr el proyecto en tu computadora

Necesitas tener **Python 3.10 o más nuevo** y **VS Code**. Abre la carpeta del proyecto en VS Code y, en la terminal (Terminal → New Terminal):

**Windows**
```
py -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
flask --app run init-db
python run.py
```

**Mac / Linux**
```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
flask --app run init-db
python3 run.py
```

Luego abre en el navegador: **http://127.0.0.1:5000**

Usuarios de demostración:

| Usuario     | Clave          | Rol       |
|-------------|----------------|-----------|
| `admin`     | `admin123`     | Dueño     |
| `encargado` | `encargado123` | Encargado |

> `flask --app run init-db` crea tu base de datos local (`colmado.db`) con datos de ejemplo.
> Cada quien tiene la suya; **no se sube a GitHub**. Si cambias las tablas y algo se rompe, borra `colmado.db` y vuelve a correr ese comando.
> El `venv` también se crea una sola vez; las próximas veces solo activas el entorno y corres `python run.py`.

---

## 2. Cómo está organizado

```
inventario-colmados/
├── run.py                  # arranca la aplicación
├── config.py               # configuración (base de datos, clave secreta)
├── requirements.txt        # librerías que se instalan con pip
└── app/
    ├── __init__.py         # crea la app y registra los módulos
    ├── utils.py            # ayudas comunes (ej: @solo_admin)
    ├── modelos/            # TABLAS de la base de datos (un archivo por módulo)
    │   ├── usuario.py
    │   └── producto.py
    ├── rutas/              # LÓGICA de cada módulo (un archivo por módulo)
    │   ├── auth.py         # inicio de sesión
    │   ├── inicio.py       # pantalla principal
    │   ├── productos.py    # ✅ MÓDULO DE EJEMPLO TERMINADO
    │   ├── ventas.py       # 🚧 esqueleto
    │   ├── clientes.py     # 🚧 esqueleto
    │   └── caja.py         # 🚧 esqueleto
    ├── templates/          # PANTALLAS (HTML). base.html es la plantilla común
    └── static/css/         # estilos propios
```

**Idea clave:** cada módulo tiene 3 partes: **modelo** (la tabla), **rutas** (lo que pasa cuando el usuario hace algo) y **plantillas** (lo que el usuario ve). Mira `productos` completo antes de empezar el tuyo.

---

## 3. Módulos y responsables

| # | Módulo | Qué incluye | Responsable |
|---|--------|-------------|-------------|
| 1 | Usuarios y acceso | Login (ya hecho), crear/editar encargados, cambiar clave | |
| 2 | Productos e inventario | Ejemplo terminado. Mejoras: agregar stock, filtro por categoría | |
| 3 | Punto de venta | Armar venta, total, efectivo o fiado, descontar stock | |
| 4 | Clientes y fiado | Clientes, deuda, abonos, historial | |
| 5 | Caja y resumen del dueño | Apertura/cierre, más vendidos, balance, vista móvil | |
| 6 | Función novedosa | Por definir entre todos | |

---

## 4. Cómo crear tu módulo (paso a paso)

Ejemplo con el módulo de **Clientes y fiado**:

1. **Modelo:** crea `app/modelos/cliente.py` con tus tablas (copia el estilo de `producto.py`).
2. **Registra el modelo:** en `app/modelos/__init__.py` agrega una línea:
   `from app.modelos.cliente import Cliente, PagoFiado`
3. **Rutas:** abre tu archivo en `app/rutas/` (ya existe como esqueleto, ej. `clientes.py`) y reemplaza el contenido siguiendo el patrón de `productos.py`.
4. **Pantallas:** crea la carpeta `app/templates/clientes/` con tus HTML (copia el estilo de `productos/lista.html` y `productos/form.html`; todos empiezan con `{% extends "base.html" %}`).
5. **Prueba:** si agregaste tablas, borra `colmado.db` y corre `flask --app run init-db`.
6. **Súbelo** con el flujo de la sección 5.

Reglas para que no se peleen los archivos: **trabaja solo en los archivos de tu módulo.** Si necesitas tocar algo común (`base.html`, `app/__init__.py`, `models/__init__.py`), avisa al grupo y haz el cambio chiquito.

---

## 5. Cómo trabajamos con GitHub (con GitHub Desktop)

Cada quien trabaja en **su propia rama**, con el nombre de su módulo (ej: `modulo-fiado`).

**Ciclo diario:**
1. Cambia a tu rama (Current Branch).
2. **Fetch origin / Pull** para traer lo nuevo.
3. Trabaja y prueba.
4. **Commit** con un mensaje corto que diga qué hiciste (ej: "agrego lista de clientes con deuda").
5. **Push origin** para subirlo.

Haz commits pequeños y seguidos, no uno gigante al final. Los cambios se juntan en la rama principal (`main`) en las **fechas de integración** y los hace quien coordina.

---

## 6. Reglas del grupo

- Nadie sube código que no pueda **explicar**. El profe evalúa el **dominio del proyecto**.
- Si usas IA, pídele que te explique línea por línea. Aprende el código, no solo lo copies.
- Todos presentamos nuestro módulo en la exposición.
- Reunión de 20 minutos por semana para mostrar avances.

---

## 7. Fechas

- **Entrega (fecha última):** martes 1 de diciembre de 2026, subiendo el enlace del proyecto a la plataforma. Confirmar con el profe si ese día también es la presentación.
- **Congelar el código:** 25 de noviembre.
- Despliegue: el grupo eligió **Render**. La guía paso a paso está en [`DESPLIEGUE.md`](DESPLIEGUE.md). Falta hacer el primer despliegue de prueba antes del 14 de noviembre.

> Las claves `admin123` y `encargado123` son solo para tu computadora. En el sitio publicado se usan otras, definidas como variables de entorno en Render.
