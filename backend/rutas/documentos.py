"""
API para cargar los Excel.

    POST /api/planes            (form-data: archivo=<excel>, fecha_entrega=YYYY-MM-DD)
    GET  /api/planes?anio=2026
    DELETE /api/planes/<codigo>/<anio>
    POST /api/liquidaciones     (form-data: archivo=<excel>, fecha_entrega=YYYY-MM-DD)
    GET  /api/liquidaciones?anio=2026
    DELETE /api/liquidaciones/<codigo>/<anio>
"""
import re
from datetime import date

from flask import Blueprint, jsonify, request

from backend.db import get_db, limpiar
from backend.servicios.excel import ErrorExcel, leer_informe_liquidacion, leer_plan_inversion

bp = Blueprint("documentos", __name__, url_prefix="/api")


def _cargar(coleccion, lector):
    archivo = request.files.get("archivo")
    if archivo is None or not archivo.filename.lower().endswith((".xlsx", ".xlsm")):
        return jsonify({"error": "Seleccione un archivo de Excel (.xlsx)."}), 400
    fecha = request.form.get("fecha_entrega") or date.today().isoformat()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", fecha):
        return jsonify({"error": "La fecha debe tener el formato AAAA-MM-DD (ej: 2025-08-15)."}), 400

    try:
        doc = lector(archivo.read())
    except ErrorExcel as e:
        return jsonify({"error": str(e)}), 400

    db = get_db()
    beneficiario = db.beneficiarios.find_one({"codigo": doc["codigo"]})
    if not beneficiario:
        return jsonify({"error": f"El código '{doc['codigo']}' del Excel no está registrado. "
                                 "Regístrelo primero como junta, institución u hogar."}), 404

    doc["fecha_entrega"] = fecha
    doc["archivo"] = archivo.filename
    doc["tipo"] = beneficiario["tipo"]
    doc["nombre_registrado"] = beneficiario.get("nombre", "")
    getattr(db, coleccion).replace_one(
        {"codigo": doc["codigo"], "anio": doc["anio"]}, dict(doc), upsert=True
    )
    return jsonify(doc), 201


def _listar(coleccion):
    filtro = {}
    if request.args.get("anio"):
        filtro["anio"] = int(request.args["anio"])
    return jsonify([limpiar(d) for d in getattr(get_db(), coleccion).find(filtro).sort("codigo", 1)])


@bp.post("/planes")
def cargar_plan():
    return _cargar("planes", leer_plan_inversion)


@bp.get("/planes")
def listar_planes():
    return _listar("planes")


@bp.delete("/planes/<codigo>/<int:anio>")
def borrar_plan(codigo, anio):
    get_db().planes.delete_one({"codigo": codigo, "anio": anio})
    return jsonify({"mensaje": "Plan eliminado."})


@bp.post("/liquidaciones")
def cargar_liquidacion():
    return _cargar("liquidaciones", leer_informe_liquidacion)


@bp.get("/liquidaciones")
def listar_liquidaciones():
    return _listar("liquidaciones")


@bp.delete("/liquidaciones/<codigo>/<int:anio>")
def borrar_liquidacion(codigo, anio):
    get_db().liquidaciones.delete_one({"codigo": codigo, "anio": anio})
    return jsonify({"mensaje": "Informe eliminado."})
