"""
API de Parámetros del sistema y Beneficio Ley Caldera por año.

    GET  /api/parametros/<anio>      -> parámetros (si no hay, los de defecto)
    PUT  /api/parametros/<anio>      -> guardar
    GET  /api/beneficios             -> lista de montos por año
    POST /api/beneficios             -> registrar/actualizar {anio, monto, fecha_registro, observacion}
    DELETE /api/beneficios/<anio>
"""
from flask import Blueprint, jsonify, request

from backend.db import get_db, limpiar
from backend.servicios.parametros import obtener_parametros

bp = Blueprint("configuracion", __name__, url_prefix="/api")

PORCENTAJES = ["porc_juntas", "porc_hogares", "porc_instituciones",
               "porc_bolsa_puntos", "porc_bolsa_disponibilidad"]
FECHAS = ["plan_fecha_inicio", "plan_fecha_fin", "liq_fecha_inicio", "liq_fecha_fin"]


@bp.get("/parametros/<int:anio>")
def ver_parametros(anio):
    return jsonify(obtener_parametros(get_db(), anio))


@bp.put("/parametros/<int:anio>")
def guardar_parametros(anio):
    datos = request.get_json(force=True) or {}
    params = obtener_parametros(get_db(), anio)
    try:
        # Todos los porcentajes llegan como fracción: 0.15 = 15%
        for c in PORCENTAJES:
            if c in datos and datos[c] not in ("", None):
                params[c] = float(datos[c])
        for c in FECHAS:
            if datos.get(c):
                params[c] = str(datos[c])
        for tabla in ("tabla_puntos", "tabla_disponibilidad"):
            if isinstance(datos.get(tabla), dict):
                params[tabla] = {str(k): float(v) for k, v in datos[tabla].items()}
        if "tope_monto_solicitado" in datos:
            params["tope_monto_solicitado"] = bool(datos["tope_monto_solicitado"])
    except ValueError:
        return jsonify({"error": "Revise que los porcentajes sean números."}), 400

    suma = params["porc_juntas"] + params["porc_hogares"] + params["porc_instituciones"]
    if abs(suma - 1) > 0.0001:
        return jsonify({"error": f"Juntas + Hogares + Instituciones debe dar 100% (da {suma*100:.2f}%)."}), 400
    if params["plan_fecha_inicio"] > params["plan_fecha_fin"] or params["liq_fecha_inicio"] > params["liq_fecha_fin"]:
        return jsonify({"error": "La fecha de inicio no puede ser mayor que la de fin."}), 400

    params["anio"] = anio
    get_db().parametros.replace_one({"anio": anio}, params, upsert=True)
    return jsonify(params)


@bp.get("/beneficios")
def listar_beneficios():
    return jsonify([limpiar(b) for b in get_db().beneficios.find().sort("anio", -1)])


@bp.post("/beneficios")
def registrar_beneficio():
    datos = request.get_json(force=True) or {}
    try:
        anio = int(datos["anio"])
        monto = float(str(datos["monto"]).replace(",", ""))
    except (KeyError, ValueError):
        return jsonify({"error": "Indique el año y el monto (números)."}), 400
    if monto <= 0:
        return jsonify({"error": "El monto debe ser mayor a cero."}), 400
    doc = {
        "anio": anio,
        "monto": monto,
        "fecha_registro": datos.get("fecha_registro", ""),
        "observacion": datos.get("observacion", ""),
    }
    get_db().beneficios.update_one({"anio": anio}, {"$set": doc}, upsert=True)
    return jsonify(doc), 201


@bp.delete("/beneficios/<int:anio>")
def borrar_beneficio(anio):
    get_db().beneficios.delete_one({"anio": anio})
    return jsonify({"mensaje": f"Beneficio {anio} eliminado."})
