import os
import sys
import unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))

from openpyxl import load_workbook

from frontend import api_cliente as api

ARCHIVO = os.path.join(AQUI, "grupo", "Datos_beneficiarios_RainbowAndSparks.xlsx")

TIPOS = {"junta": "junta", "institucion": "institucion", "hogar": "hogar"}


def normalizar(texto):
    texto = str(texto or "").strip().lower()
    texto = unicodedata.normalize("NFD", texto)
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def texto(valor):
    if valor is None:
        return ""
    if hasattr(valor, "strftime"):
        return valor.strftime("%Y-%m-%d")
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))
    return str(valor).strip()


def porcentaje(valor):
    if valor in (None, ""):
        return 0
    if isinstance(valor, (int, float)):
        return float(valor) if valor <= 1 else float(valor) / 100
    return float(str(valor).replace("%", "").replace(",", ".").strip()) / 100


def leer_filas(ruta):
    hoja = load_workbook(ruta, data_only=True).worksheets[0]
    filas = list(hoja.iter_rows(values_only=True))
    for i, fila in enumerate(filas):
        if "codigo" in [normalizar(c) for c in fila]:
            encabezados = [normalizar(c) for c in fila]
            registros = []
            for datos in filas[i + 1:]:
                if any(v not in (None, "") for v in datos):
                    registros.append(dict(zip(encabezados, datos)))
            return registros
    raise ValueError("No se encontró la fila de encabezados (Código, Tipo, Nombre...).")


def armar(r):
    tipo = TIPOS.get(normalizar(r.get("tipo")))
    if tipo is None:
        raise ValueError(f"Tipo desconocido: {r.get('tipo')}")
    datos = {
        "codigo": texto(r.get("codigo")),
        "tipo": tipo,
        "nombre": texto(r.get("nombre")),
        "cedula_juridica": texto(r.get("cedula juridica")),
        "personeria_vence": texto(r.get("vence personeria")),
        "distrito": texto(r.get("distrito")),
        "ubicacion": texto(r.get("ubicacion")),
        "telefonos": texto(r.get("telefonos")),
        "correos": texto(r.get("correos")),
        "banco": texto(r.get("banco")),
        "cuenta_corriente": texto(r.get("cuenta corriente")),
    }
    if tipo == "junta":
        datos["director"] = {"nombre": texto(r.get("director (juntas)"))}
        datos["anio_matricula"] = texto(r.get("ano matricula"))
        datos["alumnos_matriculados"] = texto(r.get("alumnos matriculados"))
    else:
        datos["presidente"] = {"nombre": texto(r.get("presidente"))}
        datos["tesorero"] = {"nombre": texto(r.get("tesorero"))}
    if tipo == "institucion":
        datos["funciones"] = texto(r.get("funciones (instituciones)"))
        datos["porcentaje"] = porcentaje(r.get("% por ley"))
    if tipo == "hogar":
        datos["poblacion"] = texto(r.get("atiende a (hogares)"))
        datos["tipo_atencion"] = texto(r.get("tipo de atencion")).lower()
        datos["puntos"] = texto(r.get("puntos (1-5)"))
        datos["horario"] = texto(r.get("horario"))
        datos["poblacion_anual"] = texto(r.get("poblacion anual"))
    return datos


def registrar(datos):
    codigo = datos["codigo"]
    try:
        api.get(f"/beneficiarios/{codigo}")
        existe = True
    except api.ErrorAPI as e:
        if "conectar" in str(e):
            raise
        existe = False
    if existe:
        api.put(f"/beneficiarios/{codigo}", datos)
        return "actualizado"
    api.post("/beneficiarios", datos)
    return "registrado"


def main():
    if not os.path.exists(ARCHIVO):
        print("No se encontró el archivo:", ARCHIVO)
        sys.exit(1)
    print("Leyendo:", os.path.basename(ARCHIVO))
    correctos = 0
    errores = 0
    for r in leer_filas(ARCHIVO):
        hecho_por = texto(r.get("hecho por"))
        try:
            datos = armar(r)
            resultado = registrar(datos)
            correctos += 1
            print(f"  OK     {datos['codigo']:8} {datos['nombre']:35} {resultado:12} ({hecho_por})")
        except api.ErrorAPI as e:
            if "conectar" in str(e):
                print("\nERROR:", e)
                sys.exit(1)
            errores += 1
            print(f"  ERROR  {texto(r.get('codigo')):8} {texto(r.get('nombre')):35} {e}")
        except ValueError as e:
            errores += 1
            print(f"  ERROR  {texto(r.get('codigo')):8} {e}")
    print(f"\nListo: {correctos} correcto(s), {errores} con error.")
    if correctos:
        print("Ya pueden cargar los planes de inversión de la carpeta datos_prueba/grupo.")


if __name__ == "__main__":
    main()
