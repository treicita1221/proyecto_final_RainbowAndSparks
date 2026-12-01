import re
from datetime import datetime

from flask import Blueprint, jsonify, request
from pymongo.errors import DuplicateKeyError

from backend.db import get_db, limpiar

bp = Blueprint("beneficiarios", __name__, url_prefix="/api/beneficiarios")

PREFIJOS = {"junta": "Jun", "institucion": "Ins", "hogar": "Hog"}

COMUNES = ["nombre", "cedula_juridica", "personeria_vence", "distrito", "ubicacion",
           "banco", "cuenta_corriente"]
OBLIGATORIOS = {
    "junta": COMUNES + ["director.nombre", "anio_matricula", "alumnos_matriculados"],
    "institucion": COMUNES + ["funciones", "presidente.nombre", "tesorero.nombre"],
    "hogar": COMUNES + ["tipo_atencion", "puntos", "horario", "poblacion_anual",
                        "presidente.nombre", "tesorero.nombre"],
}
ETIQUETAS = {
    "nombre": "Nombre", "cedula_juridica": "Cédula jurídica",
    "personeria_vence": "Vence personería", "distrito": "Distrito",
    "ubicacion": "Ubicación", "banco": "Banco", "cuenta_corriente": "Cuenta corriente",
    "director.nombre": "Nombre del director(a)", "anio_matricula": "Año de la matrícula",
    "alumnos_matriculados": "Alumnos matriculados", "funciones": "Funciones",
    "presidente.nombre": "Nombre del presidente", "tesorero.nombre": "Nombre del tesorero",
    "tipo_atencion": "Tipo de atención", "puntos": "Puntos", "horario": "Horario",
    "poblacion_anual": "Población anual atendida",
}
ENTEROS = ["alumnos_matriculados", "anio_matricula", "puntos", "poblacion_anual"]
PERSONAS = ["director", "presidente", "tesorero"]

RE_CEDULA = r"\d-\d{3}-\d{6}"
RE_CORREO = r"[^@\s,]+@[^@\s,]+\.[A-Za-z]{2,}"
RE_IBAN = r"CR\d{20}"
RE_CUENTA_CLIENTE = r"\d{17}"


def _valor(datos, ruta):
    for parte in ruta.split("."):
        if not isinstance(datos, dict):
            return None
        datos = datos.get(parte)
    return datos


def _fecha_valida(texto):
    try:
        datetime.strptime(texto, "%Y-%m-%d")
        return True
    except (TypeError, ValueError):
        return False


def _a_lista(valor):
    if isinstance(valor, str):
        return [x.strip() for x in valor.split(",") if x.strip()]
    if isinstance(valor, list):
        return [str(x).strip() for x in valor if str(x).strip()]
    return []


def _preparar(datos, codigo=None):
    tipo = datos.get("tipo")
    if tipo not in PREFIJOS:
        return None, "El tipo debe ser junta, institucion u hogar."

    faltan = [ETIQUETAS.get(c, c) for c in OBLIGATORIOS[tipo] if _valor(datos, c) in (None, "", [])]
    if faltan:
        return None, "Faltan campos obligatorios: " + ", ".join(faltan) + "."

    if codigo is None and datos.get("codigo"):
        datos["codigo"] = str(datos["codigo"]).strip().capitalize()
        if not re.fullmatch(PREFIJOS[tipo] + r"-\d{3}", datos["codigo"]):
            return None, f"El código debe tener el formato {PREFIJOS[tipo]}-001 (o déjelo vacío)."

    for campo in ENTEROS:
        if datos.get(campo) not in (None, ""):
            try:
                datos[campo] = int(float(str(datos[campo]).replace(",", "")))
            except ValueError:
                return None, f"El campo '{ETIQUETAS.get(campo, campo)}' debe ser un número entero."
    if datos.get("porcentaje") not in (None, ""):
        try:
            datos["porcentaje"] = float(str(datos["porcentaje"]).replace(",", "."))
        except ValueError:
            return None, "El porcentaje debe ser un número."

    datos["cedula_juridica"] = str(datos["cedula_juridica"]).strip()
    if not re.fullmatch(RE_CEDULA, datos["cedula_juridica"]):
        return None, "La cédula jurídica debe tener el formato 3-101-123456."

    if not _fecha_valida(datos["personeria_vence"]):
        return None, "La fecha de vencimiento de la personería debe ser real y con formato AAAA-MM-DD."

    cuenta = str(datos["cuenta_corriente"]).replace(" ", "").replace("-", "").upper()
    if not (re.fullmatch(RE_IBAN, cuenta) or re.fullmatch(RE_CUENTA_CLIENTE, cuenta)):
        return None, "La cuenta debe ser IBAN (CR + 20 dígitos) o cuenta cliente de 17 dígitos."
    datos["cuenta_corriente"] = cuenta

    datos["telefonos"] = _a_lista(datos.get("telefonos"))
    datos["correos"] = _a_lista(datos.get("correos"))
    if not datos["telefonos"]:
        return None, "Indique al menos un teléfono."
    for tel in datos["telefonos"]:
        if len(re.sub(r"\D", "", tel)) < 8:
            return None, f"El teléfono '{tel}' debe tener al menos 8 dígitos."
    for correo in datos["correos"]:
        if not re.fullmatch(RE_CORREO, correo):
            return None, f"El correo '{correo}' no es válido."

    for p in PERSONAS:
        persona = datos.get(p)
        if isinstance(persona, dict) and persona.get("correo"):
            if not re.fullmatch(RE_CORREO, persona["correo"].strip()):
                return None, f"El correo del {p} no es válido."

    if tipo == "junta":
        if datos["alumnos_matriculados"] <= 0:
            return None, "Los alumnos matriculados deben ser mayores que 0."
        if not 2000 <= datos["anio_matricula"] <= 2100:
            return None, "El año de la matrícula no es válido."

    if tipo == "institucion":
        if not 0 <= datos.get("porcentaje", 0) <= 1:
            return None, "El porcentaje de la institución debe estar entre 0% y 100%."

    if tipo == "hogar":
        if not 1 <= datos["puntos"] <= 5:
            return None, "Los puntos del hogar deben ser de 1 a 5."
        if datos.get("tipo_atencion") not in ("temporal", "permanente", "ambas"):
            return None, "Tipo de atención: temporal, permanente o ambas."
        if datos["poblacion_anual"] <= 0:
            return None, "La población anual atendida debe ser mayor que 0."

    return datos, None


def _revisar_repetidos(db, datos, codigo):
    otro = db.beneficiarios.find_one({"cedula_juridica": datos["cedula_juridica"],
                                      "codigo": {"$ne": codigo}})
    if otro:
        return f"La cédula jurídica {datos['cedula_juridica']} ya está registrada en {otro['codigo']} ({otro['nombre']})."
    if datos["tipo"] == "institucion":
        suma = datos.get("porcentaje", 0)
        for i in db.beneficiarios.find({"tipo": "institucion", "codigo": {"$ne": codigo}}):
            suma += float(i.get("porcentaje") or 0)
        if suma > 1.0000001:
            return f"Con este porcentaje las instituciones sumarían {suma * 100:g}%. No puede pasar de 100%."
    return None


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
    texto = (request.args.get("buscar") or "").strip()
    if texto:
        patron = {"$regex": re.escape(texto), "$options": "i"}
        filtro["$or"] = [{"codigo": patron}, {"nombre": patron}, {"cedula_juridica": patron}]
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
    error = _revisar_repetidos(db, datos, datos["codigo"])
    if error:
        return jsonify({"error": error}), 409
    try:
        db.beneficiarios.insert_one(dict(datos))
    except DuplicateKeyError:
        return jsonify({"error": f"Ya existe el código {datos['codigo']}."}), 409
    return jsonify(datos), 201


@bp.put("/<codigo>")
def modificar(codigo):
    db = get_db()
    actual = db.beneficiarios.find_one({"codigo": codigo})
    if not actual:
        return jsonify({"error": "No existe ese código."}), 404
    datos, error = _preparar(request.get_json(force=True) or {}, codigo)
    if error:
        return jsonify({"error": error}), 400
    if datos["tipo"] != actual["tipo"]:
        return jsonify({"error": "No se puede cambiar el tipo de un beneficiario ya registrado."}), 400
    datos["codigo"] = codigo
    error = _revisar_repetidos(db, datos, codigo)
    if error:
        return jsonify({"error": error}), 409
    db.beneficiarios.replace_one({"codigo": codigo}, datos)
    return jsonify(limpiar(datos))


@bp.delete("/<codigo>")
def borrar(codigo):
    db = get_db()
    if not db.beneficiarios.find_one({"codigo": codigo}):
        return jsonify({"error": "No existe ese código."}), 404
    usos = []
    for coleccion, texto in (("planes", "plan(es) de inversión"),
                             ("liquidaciones", "informe(s) de liquidación"),
                             ("distribuciones", "distribución(es)")):
        cantidad = db[coleccion].count_documents({"codigo": codigo})
        if cantidad:
            usos.append(f"{cantidad} {texto}")
    if usos:
        return jsonify({"error": f"No se puede eliminar {codigo} porque tiene " + ", ".join(usos)
                                 + " registrados. Esos datos forman parte del historial de fondos."}), 409
    db.beneficiarios.delete_one({"codigo": codigo})
    return jsonify({"mensaje": f"{codigo} eliminado."})
