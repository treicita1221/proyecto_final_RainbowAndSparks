"""
DATOS DE PRUEBA
---------------
Ejecútelo UNA vez (con MongoDB encendido) para llenar la base con ejemplos:

    python datos_prueba/cargar_datos_prueba.py

Qué hace:
  1. BORRA la base "ley_caldera" y la vuelve a llenar.
  2. Registra 6 juntas, 14 instituciones y 5 hogares (los 5 del Excel del profe).
  3. Registra el beneficio Ley Caldera 2026 (¢700,000,000 como en el Excel del profe) y 2027.
  4. Crea Excels de planes de inversión y liquidaciones (mismo formato del profe)
     en la carpeta datos_prueba/excels/ y los carga.
  5. Ejecuta la distribución 2026 (para tener historial) y deja 2027 listo para
     que ustedes lo ejecuten desde la ventana.

En 2027 hay 4 casos rechazados a propósito para mostrar la consulta de rechazados:
  - Escuela Isla Chira: no entregó plan de inversión.
  - Albergue Ofir: entregó el plan tarde.
  - Museo Histórico Marino: personería jurídica vencida.
  - CATUP: no entregó el informe de liquidación de los fondos 2026.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))

from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side  # noqa: E402

from backend.servicios.distribucion import ejecutar_distribucion  # noqa: E402
from backend.servicios.excel import leer_informe_liquidacion, leer_plan_inversion  # noqa: E402
from backend.servicios.parametros import parametros_por_defecto  # noqa: E402

CARPETA_EXCEL = os.path.join(AQUI, "excels")


# ---------------------------------------------------------------------------
# Beneficiarios
# ---------------------------------------------------------------------------
def _persona(nombre, cedula, tel, correo):
    return {"nombre": nombre, "cedula": cedula, "telefono": tel, "correo": correo}


def _comunes(codigo, tipo, nombre, cedula, vence, distrito, ubicacion, tel, correo, banco, cuenta):
    return {"codigo": codigo, "tipo": tipo, "nombre": nombre, "cedula_juridica": cedula,
            "personeria_vence": vence, "distrito": distrito, "ubicacion": ubicacion,
            "telefonos": [tel], "correos": [correo], "banco": banco, "cuenta_corriente": cuenta}


JUNTAS = [
    # codigo, nombre, distrito, alumnos, director, objetivo 2026, objetivo 2027
    ("Jun-001", "Escuela Nuestra Señora de Sion", "Puntarenas", 650, "María Fernanda Rojas", 60_000_000, 95_000_000),
    ("Jun-002", "Escuela Fray Casiano de Madrid", "Puntarenas", 820, "Carlos Jiménez Mora", 98_000_000, 120_000_000),
    ("Jun-003", "Escuela El Roble", "El Roble", 540, "Ana Lucía Vargas", 64_000_000, 60_000_000),
    ("Jun-004", "Escuela de Chomes", "Chomes", 210, "José Pablo Solano", 30_000_000, 30_000_000),
    ("Jun-005", "Escuela Riojalandia", "Barranca", 760, "Karla Méndez Arias", 92_000_000, 110_000_000),
    ("Jun-006", "Escuela Isla Chira", "Chira", 95, "Luis Diego Castro", 12_000_000, None),  # 2027 sin plan
]

INSTITUCIONES = [
    # codigo, nombre, % ley, funciones, objetivo 2026
    ("Ins-001", "Casa de la Cultura de Puntarenas", 0.02, "Promoción del arte y la cultura del cantón.", 16_000_000),
    ("Ins-002", "Comité Cantonal de Deportes y Recreación", 0.05, "Fomento del deporte y la recreación.", 25_000_000),
    ("Ins-003", "Programa Limpieza de Playas", 0.04, "Limpieza y mantenimiento de playas.", 22_000_000),
    ("Ins-004", "IMAS Puntarenas", 0.02, "Atención de familias en pobreza.", 16_000_000),
    ("Ins-005", "CCSS Hospital Monseñor Sanabria", 0.02, "Servicios de salud.", 16_000_000),
    ("Ins-006", "Bomberos de Puntarenas", 0.02, "Atención de emergencias e incendios.", 16_000_000),
    ("Ins-007", "ICT Oficina Regional Pacífico Central", 0.015, "Promoción turística.", 14_000_000),
    ("Ins-008", "CATUP Cámara de Turismo de Puntarenas", 0.015, "Desarrollo del sector turístico.", 14_000_000),
    ("Ins-009", "MOPT Regional Puntarenas", 0.015, "Obras públicas y transportes.", 14_000_000),
    ("Ins-010", "Parque Marino del Pacífico", 0.10, "Conservación e investigación marina.", 38_000_000),
    ("Ins-011", "Cruz Roja Puntarenas", 0.01, "Atención prehospitalaria.", 8_000_000),  # pide poco: se topa
    ("Ins-012", "Mantenimiento Vial Cantonal", 0.10, "Reparación de calles del cantón.", 38_000_000),
    ("Ins-013", "Museo Histórico Marino", 0.02, "Conservación de la historia portuaria.", 16_000_000),
    ("Ins-014", "Biblioteca Cantonal de Puntarenas", 0.015, "Servicios bibliotecarios.", 14_000_000),
]

HOGARES = [
    # codigo, nombre (Excel profe), puntos, tipo_atencion, atendidos, poblacion, objetivo 2026
    ("Hog-001", "Centro Diurno Luz de Amor", 1, "permanente", 187, "ancianos", 24_000_000),
    ("Hog-002", "Hogar Cristiano", 5, "ambas", 335, "infantes", 42_000_000),
    ("Hog-003", "Albergue Ofir", 3, "permanente", 120, "infantes", 19_000_000),
    ("Hog-004", "Centro de Ancianos Luz de Amor", 3, "permanente", 118, "ancianos", 18_500_000),
    ("Hog-005", "Hogar de Ancianos Miguel Moreno", 5, "ambas", 125, "ancianos", 22_000_000),
]


def crear_beneficiarios():
    lista = []
    for i, (cod, nombre, distrito, alumnos, director, _, _) in enumerate(JUNTAS, start=1):
        b = _comunes(cod, "junta", nombre, f"3-008-{100200 + i}", "2029-12-31", distrito,
                     f"Centro de {distrito}", f"2661-{1100 + i}", f"junta{i}@mep.go.cr",
                     "Banco Nacional", f"CR0501510000100{i:07d}")
        b.update({"director": _persona(director, f"6-{300 + i}-{450 + i}", f"8800-{1000 + i}",
                                       f"director{i}@mep.go.cr"),
                  "anio_matricula": 2026, "alumnos_matriculados": alumnos})
        lista.append(b)
    for i, (cod, nombre, pct, funciones, _) in enumerate(INSTITUCIONES, start=1):
        vence = "2026-03-31" if cod == "Ins-013" else "2030-06-30"
        b = _comunes(cod, "institucion", nombre, f"3-007-{200300 + i}", vence, "Puntarenas",
                     "Paseo de los Turistas, Puntarenas", f"2661-{2200 + i}", f"info{i}@institucion.cr",
                     "Banco de Costa Rica", f"CR0901520000200{i:07d}")
        b.update({"funciones": funciones, "porcentaje": pct,
                  "presidente": _persona(f"Presidente {nombre.split()[0]} {i}", f"6-{400 + i}-{100 + i}",
                                         f"8700-{2000 + i}", f"presidente{i}@institucion.cr"),
                  "tesorero": _persona(f"Tesorero {nombre.split()[0]} {i}", f"6-{500 + i}-{200 + i}",
                                       f"8600-{3000 + i}", f"tesorero{i}@institucion.cr")})
        lista.append(b)
    for i, (cod, nombre, puntos, atencion, atendidos, poblacion, _) in enumerate(HOGARES, start=1):
        b = _comunes(cod, "hogar", nombre, f"3-002-{300400 + i}", "2030-01-31", "Puntarenas",
                     "Barrio El Carmen, Puntarenas", f"2661-{3300 + i}", f"hogar{i}@hogares.cr",
                     "Banco Popular", f"CR4301610000300{i:07d}")
        b.update({"poblacion": poblacion, "tipo_atencion": atencion, "puntos": puntos,
                  "horario": "Lunes a domingo 24 horas" if atencion != "temporal" else "L-V 7am a 5pm",
                  "poblacion_anual": atendidos,
                  "presidente": _persona(f"Presidenta Hogar {i}", f"6-{600 + i}-{300 + i}",
                                         f"8500-{4000 + i}", f"pres.hogar{i}@hogares.cr"),
                  "tesorero": _persona(f"Tesorero Hogar {i}", f"6-{700 + i}-{400 + i}",
                                       f"8400-{5000 + i}", f"tes.hogar{i}@hogares.cr")})
        lista.append(b)
    return lista


# ---------------------------------------------------------------------------
# Excels con el formato del profe
# ---------------------------------------------------------------------------
NEGRITA = Font(bold=True)
ENCABEZADO = PatternFill("solid", fgColor="DDEBF7")
BORDE = Border(*(Side(style="thin"),) * 4)
NUM = '#,##0.00'

ITEMS = {
    "junta": [("Reparación de techo de aulas", "Ferretería El Lagar Barranca", 1, 0.45),
              ("Pupitres unipersonales", "Muebles Escolares del Pacífico", 60, 0.25),
              ("Computadoras para laboratorio", "Importadora Tecnológica Punt", 15, 0.30)],
    "institucion": [("Equipo especializado", "Distribuidora Central S.A.", 2, 0.55),
                    ("Materiales de trabajo", "Ferretería El Lagar Barranca", 40, 0.25),
                    ("Mano de obra / instalación", "Hnos. Fallas Espinoza Punt", 1, 0.20)],
    "hogar": [("Alimentación (víveres) anual", "Súper Mayoreo Puntarenas", 12, 0.50),
              ("Camas y colchones ortopédicos", "Muebles Del Puerto", 10, 0.30),
              ("Medicamentos e insumos", "Farmacia Fischel Puntarenas", 12, 0.20)],
}


def _encabezado(ws, titulo, codigo, nombre, periodo):
    ws["A1"], ws["A2"], ws["A3"] = "Municipalidad de Puntarenas", titulo, "Ley Caldera (8461)"
    for c in ("A1", "A2", "A3"):
        ws[c].font = Font(bold=True, size=12)
    for fila, (etiqueta, valor) in enumerate(
            [("Código Asignado", codigo), ("Institución", nombre), ("Encargada", "Encargado(a) de proyecto"),
             ("Periodo", periodo)], start=5):
        ws.cell(fila, 1, etiqueta).font = NEGRITA
        ws.cell(fila, 2, valor)
    ws.column_dimensions["A"].width = 24
    for col in "GHIJK":
        ws.column_dimensions[col].width = 16
    ws.column_dimensions["G"].width = 30


def generar_plan(beneficiario, anio, total_objetivo, ruta):
    wb = Workbook()
    ws = wb.active
    _encabezado(ws, "Solicitud de Fondos para proyectos de Inversión", beneficiario["codigo"],
                beneficiario["nombre"], f"{anio - 1} - {anio}")
    ws["A10"] = "Descripción del proyecto"
    ws["A10"].font = NEGRITA
    ws["C10"] = f"Proyecto de inversión {anio} para {beneficiario['nombre']}."
    ws.merge_cells("C10:K12")
    ws["C10"].alignment = Alignment(wrap_text=True, vertical="top")

    encabezados = {1: "Detalle", 7: "Proveedor", 8: "Proforma", 9: "Cantidad", 10: "Pre Unitario", 11: "Sutotal"}
    for col, texto in encabezados.items():
        c = ws.cell(14, col, texto)
        c.font, c.fill, c.border = NEGRITA, ENCABEZADO, BORDE
    fila = 15
    for detalle, proveedor, cantidad, fraccion in ITEMS[beneficiario["tipo"]]:
        unitario = round(total_objetivo * fraccion / cantidad, 0)
        ws.cell(fila, 1, detalle)
        ws.cell(fila, 7, proveedor)
        ws.cell(fila, 8, 2300000 + fila)
        ws.cell(fila, 9, cantidad)
        ws.cell(fila, 10, unitario).number_format = NUM
        ws.cell(fila, 11, f"=J{fila}*I{fila}").number_format = NUM
        fila += 1
    ws.cell(fila, 9, "Total Inversión").font = NEGRITA
    ws.cell(fila, 11, f"=SUM(K15:K{fila - 1})").number_format = NUM
    wb.save(ruta)


def generar_liquidacion(beneficiario, anio, monto_asignado, porcentaje_usado, ruta):
    wb = Workbook()
    ws = wb.active
    _encabezado(ws, "Informe de liquidación de fondos municipales otorgados", beneficiario["codigo"],
                beneficiario["nombre"], f"{anio - 1} - {anio}")
    ws["A9"] = "Monto asignado"
    ws["A9"].font = NEGRITA
    ws["B9"] = monto_asignado
    ws["B9"].number_format = NUM
    ws["A11"] = "Descripción de la inversión de fondos"
    ws["A11"].font = NEGRITA
    ws["C11"] = "Se ejecutó el proyecto según el plan de inversión aprobado."
    ws.merge_cells("C11:K13")
    ws["I15"] = "Montos"
    encabezados = {1: "Detalle", 7: "Proveedor", 8: "Factura", 9: "Requerido", 10: "Asignado", 11: "Faltante"}
    for col, texto in encabezados.items():
        c = ws.cell(16, col, texto)
        c.font, c.fill, c.border = NEGRITA, ENCABEZADO, BORDE
    usado = monto_asignado * porcentaje_usado
    fila = 17
    for detalle, proveedor, _, fraccion in ITEMS[beneficiario["tipo"]]:
        asignado = round(usado * fraccion, 0)
        ws.cell(fila, 1, detalle)
        ws.cell(fila, 7, proveedor)
        ws.cell(fila, 8, 145000 + fila)
        ws.cell(fila, 9, round(asignado * 1.1, 0)).number_format = NUM
        ws.cell(fila, 10, asignado).number_format = NUM
        ws.cell(fila, 11, f"=I{fila}-J{fila}").number_format = NUM
        fila += 1
    ws.cell(fila, 8, "Totales").font = NEGRITA
    for col in "IJK":
        ws[f"{col}{fila}"] = f"=SUM({col}17:{col}{fila - 1})"
    ws.cell(fila + 1, 9, "Sobrante")
    ws[f"J{fila + 1}"] = f"=B9-J{fila}"
    wb.save(ruta)


def _cargar_excel(coleccion, lector, ruta, fecha, tipo, nombre):
    with open(ruta, "rb") as f:
        doc = lector(f.read())
    doc.update({"fecha_entrega": fecha, "archivo": os.path.basename(ruta),
                "tipo": tipo, "nombre_registrado": nombre})
    coleccion.replace_one({"codigo": doc["codigo"], "anio": doc["anio"]}, doc, upsert=True)


# ---------------------------------------------------------------------------
def cargar(db, carpeta=CARPETA_EXCEL):
    os.makedirs(carpeta, exist_ok=True)
    for nombre in ("beneficiarios", "parametros", "beneficios", "planes",
                   "liquidaciones", "distribuciones", "rechazos"):
        db[nombre].delete_many({})

    beneficiarios = crear_beneficiarios()
    db.beneficiarios.insert_many([dict(b) for b in beneficiarios])
    por_codigo = {b["codigo"]: b for b in beneficiarios}

    for anio in (2026, 2027):
        db.parametros.insert_one(parametros_por_defecto(anio))
    db.beneficios.insert_many([
        {"anio": 2026, "monto": 700_000_000, "fecha_registro": "2025-12-15",
         "observacion": "Monto del Excel de ejemplo del profe"},
        {"anio": 2027, "monto": 760_000_000, "fecha_registro": "2026-11-10",
         "observacion": "Monto de prueba"},
    ])

    objetivos_2026 = {}
    objetivos_2027 = {}
    for cod, *_, o26, o27 in JUNTAS:
        objetivos_2026[cod], objetivos_2027[cod] = o26, o27
    for cod, _, _, _, o26 in INSTITUCIONES:
        factor = 1.08 if cod == "Ins-011" else 1.4  # Cruz Roja pide poco
        objetivos_2026[cod], objetivos_2027[cod] = o26, round(o26 * factor, -3)
    for cod, *_, o26 in HOGARES:
        objetivos_2026[cod], objetivos_2027[cod] = o26, round(o26 * 1.1, -3)

    # --- Año 2026: planes entregados en 2025 y distribución ---
    for i, (cod, objetivo) in enumerate(objetivos_2026.items()):
        b = por_codigo[cod]
        ruta = os.path.join(carpeta, f"Plan_Inversion_{cod}_2025-2026.xlsx")
        generar_plan(b, 2026, objetivo, ruta)
        _cargar_excel(db.planes, leer_plan_inversion, ruta, f"2025-0{3 + i % 6}-1{i % 9}", b["tipo"], b["nombre"])
    resultado_2026 = ejecutar_distribucion(db, 2026, guardar=True)

    # --- Liquidaciones de los fondos 2026 (entregadas durante 2026) ---
    for i, fila in enumerate(resultado_2026["distribucion"]):
        if fila["codigo"] == "Ins-008":  # CATUP no presenta liquidación
            continue
        b = por_codigo[fila["codigo"]]
        ruta = os.path.join(carpeta, f"Informe_Liquidacion_{b['codigo']}_2025-2026.xlsx")
        generar_liquidacion(b, 2026, fila["otorgado"], 0.80 + (i % 5) * 0.05, ruta)
        _cargar_excel(db.liquidaciones, leer_informe_liquidacion, ruta, f"2026-0{2 + i % 7}-2{i % 8}",
                      b["tipo"], b["nombre"])

    # --- Planes 2027 (entregados en 2026) ---
    for i, (cod, objetivo) in enumerate(objetivos_2027.items()):
        if objetivo is None:  # Escuela Isla Chira no entrega
            continue
        b = por_codigo[cod]
        ruta = os.path.join(carpeta, f"Plan_Inversion_{cod}_2026-2027.xlsx")
        generar_plan(b, 2027, objetivo, ruta)
        fecha = "2026-10-20" if cod == "Hog-003" else f"2026-0{4 + i % 5}-1{i % 9}"  # Ofir tarde
        _cargar_excel(db.planes, leer_plan_inversion, ruta, fecha, b["tipo"], b["nombre"])

    return resultado_2026


if __name__ == "__main__":
    from backend.db import get_db
    respuesta = input("Esto BORRA la base 'ley_caldera' y carga datos de prueba. ¿Continuar? (s/n): ")
    if respuesta.strip().lower() != "s":
        print("Cancelado.")
        sys.exit()
    try:
        r = cargar(get_db())
    except Exception as e:  # MongoDB apagado, etc.
        print("ERROR:", e)
        print("¿Está encendido MongoDB? Abra MongoDB Compass y conéctese para revisar.")
        sys.exit(1)
    print("Listo. Datos de prueba cargados.")
    print(f"  Distribución 2026 ejecutada: {len(r['distribucion'])} beneficiarios recibieron dinero.")
    print(f"  Excels de ejemplo en: {CARPETA_EXCEL}")
    print("  Ahora abra el programa y ejecute la distribución del año 2027.")
