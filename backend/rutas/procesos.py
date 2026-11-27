"""
API de procesos y consultas.

    POST /api/distribucion/<anio>          -> ejecuta el reparto y lo guarda
    GET  /api/distribucion/<anio>          -> lo último que se guardó
    GET  /api/rechazados/<anio>            -> beneficiarios que no aplican y por qué
    GET  /api/reporte-liquidacion/<anio>   -> solicitado / otorgado / aplicado / sin usar
"""
from flask import Blueprint, jsonify

from backend.db import get_db, limpiar
from backend.servicios.distribucion import (ErrorDistribucion, consultar_rechazados,
                                            ejecutar_distribucion, reporte_liquidacion)

bp = Blueprint("procesos", __name__, url_prefix="/api")


@bp.post("/distribucion/<int:anio>")
def distribuir(anio):
    try:
        return jsonify(ejecutar_distribucion(get_db(), anio, guardar=True))
    except ErrorDistribucion as e:
        return jsonify({"error": str(e)}), 400


@bp.get("/distribucion/<int:anio>")
def ver_distribucion(anio):
    db = get_db()
    beneficio = limpiar(db.beneficios.find_one({"anio": anio})) or {}
    filas = [limpiar(d) for d in db.distribuciones.find({"anio": anio}).sort("nombre", 1)]
    return jsonify({
        "anio": anio,
        "monto_total": beneficio.get("monto", 0),
        "fecha_proceso": beneficio.get("fecha_proceso", ""),
        "resumen": beneficio.get("resumen_distribucion", {}),
        "distribucion": filas,
    })


@bp.get("/rechazados/<int:anio>")
def rechazados(anio):
    return jsonify(consultar_rechazados(get_db(), anio))


@bp.get("/reporte-liquidacion/<int:anio>")
def ver_reporte(anio):
    return jsonify(reporte_liquidacion(get_db(), anio))
