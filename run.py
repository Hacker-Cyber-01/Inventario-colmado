from app import create_app

app = create_app()

if __name__ == "__main__":
    # debug=True recarga el servidor solo cuando cambias un archivo.
    # En el hosting NO se usa este bloque (se usa gunicorn o similar).
    app.run(debug=True)
