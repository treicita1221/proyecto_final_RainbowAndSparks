"""
API de Juntas, Instituciones y Hogares (datos maestros).

    GET    /api/beneficiarios?tipo=junta        -> lista
    GET    /api/beneficiarios/<codigo>          -> uno
    POST   /api/beneficiarios                   -> crear
    PUT    /api/beneficiarios/<codigo>          -> modificar
    DELETE /api/beneficiarios/<codigo>          -> borrar
"""
from flask import Blueprint, jsonify, request
from pymongo.errors import DuplicateKeyError

from backend.db import get_db, limpiar

bp = Blueprint("beneficiarios", __name__, url_prefix="/api/beneficiarios")

PREFIJOS = {"junta": "Jun", "institucion": "Ins", "hogar": "Hog"}

# Campos obligatorios por tipo
COMUNES = ["nombre", "cedula_juridica", "personeria_vence", "distrito", "ubicacion",
           "banco", "cuenta_corriente"]
OBLIGATORIOS = {
    "junta": COMUNES + ["director.nombre", "anio_matricula", "alumnos_matriculados"],
    "institucion": COMUNES + ["funciones", "presidente.nombre", "tesorero.nombre"],
    "hogar": COMUNES + ["tipo_atencion", "puntos", "horario", "poblacion_anual",
                        "presidente.nombre", "tesorero.nombre"],
}
NUMERICOS = ["alumnos_matriculados", "anio_matricula", "porcentaje", "puntos", "poblacion_anual"]


def _valor(datos, ruta):
    for parte in ruta.split("."):
        if not isinstance(datos, dict):
            return None
        datos = datos.get(parte)
    return datos


def _preparar(datos):
    """Valida y convierte tipos. Devuelve (datos, error)."""
    tipo = datos.get("tipo")
    if tipo not in PREFIJOS:
        return None, "El tipo debe ser junta, institucion u hogar."
    faltan = [c for c in OBLIGATORIOS[tipo] if _valor(datos, c) in (None, "", [])]
    if faltan:
        return None, "Faltan campos obligatorios: " + ", ".join(faltan)

    for campo in NUMERICOS:
        if campo in datos and datos[campo] not in (None, ""):
            try:
                n = float(str(datos[campo]).replace(",", ""))
                datos[campo] = int(n) if campo in ("puntos", "anio_matricula") else n
            except ValueError:
                return None, f"El campo '{campo}' debe ser un número."
    # porcentaje viene como fracción: 0.02 = 2%  (la ventana ya divide entre 100)
    if tipo == "institucion" and not 0 <= datos.get("porcentaje", 0) <= 1:
        return None, "El porcentaje de la institución debe estar entre 0% y 100%."
    if tipo == "hogar":
        if not 1 <= int(datos.get("puntos", 0)) <= 5:
            return None, "Los puntos del hogar deben ser de 1 a 5."
        if datos.get("tipo_atencion") not in ("temporal", "permanente", "ambas"):
            return None, "Tipo de atención: temporal, permanente o ambas."

    for campo in ("telefonos", "correos"):
        if isinstance(datos.get(campo), str):
            datos[campo] = [x.strip() for x in datos[campo].split(",") if x.strip()]
    return datos, None


def _siguiente_codigo(db, tipo):
    prefijo = PREFIJOS[tipo]
    numeros = []
    for b in db.beneficiarios.find({"codigo": {"$regex": f"^{prefijo}-"}}, {"codigo": 1}):
        try:
            numeros.append(int(b["codigo"].split("-")[1]))
        except (IndexError, ValueError):
            pass
    return f"{prefijo}-{(max(numeros) + 1 if numeros else 1):03d}"


@bp.get("")
def listar():
    filtro = {}
    if request.args.get("tipo"):
        filtro["tipo"] = request.args["tipo"]
    datos = [limpiar(b) for b in get_db().beneficiarios.find(filtro).sort("codigo", 1)]
    return jsonify(datos)


@bp.get("/<codigo>")
def obtener(codigo):
    b = limpiar(get_db().beneficiarios.find_one({"codigo": codigo}))
    if not b:
        return jsonify({"error": "No existe ese código."}), 404
    return jsonify(b)


@bp.post("")
def crear():
    datos, error = _preparar(request.get_json(force=True) or {})
    if error:
        return jsonify({"error": error}), 400
    db = get_db()
    if not datos.get("codigo"):
        datos["codigo"] = _siguiente_codigo(db, datos["tipo"])
    try:
        db.beneficiarios.insert_one(dict(datos))
    except DuplicateKeyError:
        return jsonify({"error": f"Ya existe el código {datos['codigo']}."}), 409
    return jsonify(datos), 201


@bp.put("/<codigo>")
def modificar(codigo):
    datos, error = _preparar(request.get_json(force=True) or {})
    if error:
        return jsonify({"error": error}), 400
    datos["codigo"] = codigo
    r = get_db().beneficiarios.replace_one({"codigo": codigo}, datos)
    if r.matched_count == 0:
        return jsonify({"error": "No existe ese código."}), 404
    return jsonify(limpiar(datos))


@bp.delete("/<codigo>")
def borrar(codigo):
    r = get_db().beneficiarios.delete_one({"codigo": codigo})
    if r.deleted_count == 0:
        return jsonify({"error": "No existe ese código."}), 404
    return jsonify({"mensaje": f"{codigo} eliminado."})
