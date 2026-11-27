"""
Cliente HTTP: la ventana (Tkinter) habla con la API (Flask) por aquí.
Toda la comunicación es HTTP 1.1 con JSON usando la librería requests.
"""
import requests

from backend.config import API_HOST, API_PORT

URL = f"http://{API_HOST}:{API_PORT}/api"


class ErrorAPI(Exception):
    pass


def _respuesta(r):
    try:
        datos = r.json()
    except ValueError:
        datos = {}
    if r.status_code >= 400:
        raise ErrorAPI(datos.get("error") if isinstance(datos, dict) else f"Error {r.status_code}")
    return datos


def _llamar(metodo, ruta, **kwargs):
    try:
        r = requests.request(metodo, URL + ruta, timeout=30, **kwargs)
    except requests.ConnectionError:
        raise ErrorAPI("No se pudo conectar con la API.\n\n"
                       "¿Ejecutaron primero run_api.py y está abierta esa ventana?")
    return _respuesta(r)


def get(ruta, **params):
    return _llamar("GET", ruta, params=params)


def post(ruta, datos=None):
    return _llamar("POST", ruta, json=datos or {})


def put(ruta, datos):
    return _llamar("PUT", ruta, json=datos)


def delete(ruta):
    return _llamar("DELETE", ruta)


def subir_excel(ruta, archivo, fecha_entrega):
    with open(archivo, "rb") as f:
        nombre = archivo.replace("\\", "/").split("/")[-1]
        return _llamar("POST", ruta,
                       files={"archivo": (nombre, f)},
                       data={"fecha_entrega": fecha_entrega})
