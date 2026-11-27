"""
PASO 1: Ejecute este archivo PRIMERO (enciende la API).
Déjelo abierto mientras usa el programa.
"""
from backend.app import create_app
from backend.config import API_HOST, API_PORT

if __name__ == "__main__":
    app = create_app()
    print("=" * 60)
    print(f" API Ley Caldera corriendo en http://{API_HOST}:{API_PORT}/api")
    print(f" Pruebe en el navegador: http://{API_HOST}:{API_PORT}/api/estado")
    print(" NO cierre esta ventana. Ahora ejecute run_app.py")
    print("=" * 60)
    app.run(host=API_HOST, port=API_PORT, debug=False)
