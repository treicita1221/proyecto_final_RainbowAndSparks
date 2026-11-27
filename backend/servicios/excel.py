"""
Lectura (solo lectura) de los Excel de Plan de Inversión e Informe de Liquidación.

Se basa en el formato que dio el profe:
    Columna A tiene las etiquetas ("Código Asignado", "Institución", "Periodo", ...)
    Columna B tiene el valor.
    Hay una fila de encabezados que empieza con "Detalle" y abajo vienen las líneas.

En lugar de usar filas fijas (A15, A17...), el código BUSCA las etiquetas,
así funciona aunque el Excel tenga una fila más o una menos.
Los totales NO se leen de las fórmulas: se calculan aquí en Python.
"""
import io
import re
import unicodedata

from openpyxl import load_workbook


class ErrorExcel(Exception):
    pass


def _normalizar(texto):
    """'Código Asignado ' -> 'codigo asignado' (sin tildes, minúscula)."""
    if texto is None:
        return ""
    texto = str(texto).strip().lower()
    texto = unicodedata.normalize("NFD", texto)
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def _numero(valor):
    """Convierte a número. Si es una fórmula o texto vacío devuelve None."""
    if valor is None:
        return None
    if isinstance(valor, (int, float)):
        return float(valor)
    texto = str(valor).strip()
    if texto.startswith("="):
        return None
    texto = texto.replace("¢", "").replace(",", "").replace(" ", "")
    try:
        return float(texto)
    except ValueError:
        return None


def _abrir(contenido):
    try:
        wb = load_workbook(io.BytesIO(contenido), data_only=False)
    except Exception as e:  # archivo dañado o que no es Excel
        raise ErrorExcel(f"No se pudo abrir el Excel: {e}")
    return wb.worksheets[0]


def _buscar_etiqueta(hoja, *etiquetas):
    """Busca en la columna A una etiqueta y devuelve el primer valor a la derecha."""
    buscadas = [_normalizar(e) for e in etiquetas]
    for fila in hoja.iter_rows():
        if _normalizar(fila[0].value) in buscadas:
            for celda in fila[1:]:
                if celda.value not in (None, ""):
                    return celda.value
    return None


def _buscar_descripcion(hoja):
    for fila in hoja.iter_rows():
        if _normalizar(fila[0].value).startswith("descripcion"):
            for celda in fila[1:]:
                if celda.value not in (None, ""):
                    return str(celda.value).strip()
    return ""


def _anio_de_periodo(periodo):
    """'2022 - 2023' -> 2023 (el año del presupuesto es el segundo)."""
    numeros = re.findall(r"\d{4}", str(periodo or ""))
    if not numeros:
        raise ErrorExcel("No se encontró el 'Periodo' (ejemplo: 2025 - 2026).")
    return int(numeros[-1])


def _leer_tabla(hoja):
    """Devuelve una lista de diccionarios {encabezado: valor} de la tabla 'Detalle'."""
    fila_encabezado = None
    for fila in hoja.iter_rows():
        if _normalizar(fila[0].value) == "detalle":
            fila_encabezado = fila
            break
    if fila_encabezado is None:
        raise ErrorExcel("No se encontró la fila de encabezados que empieza con 'Detalle'.")

    columnas = {}
    for celda in fila_encabezado:
        nombre = _normalizar(celda.value)
        if nombre:
            columnas[nombre] = celda.column  # número de columna (1 = A)

    filas = []
    for fila in hoja.iter_rows(min_row=fila_encabezado[0].row + 1):
        detalle = fila[0].value
        if detalle in (None, ""):
            break  # se terminó la tabla
        datos = {"detalle": str(detalle).strip()}
        for nombre, col in columnas.items():
            if nombre == "detalle":
                continue
            datos[nombre] = fila[col - 1].value
        filas.append(datos)
    return filas


def _datos_generales(hoja):
    codigo = _buscar_etiqueta(hoja, "Código Asignado", "Codigo")
    if not codigo:
        raise ErrorExcel("No se encontró el 'Código Asignado' en el Excel.")
    periodo = _buscar_etiqueta(hoja, "Periodo", "Período")
    return {
        "codigo": str(codigo).strip(),
        "nombre": str(_buscar_etiqueta(hoja, "Institución", "Institucion", "Junta", "Hogar", "Nombre") or "").strip(),
        "encargado": str(_buscar_etiqueta(hoja, "Encargada", "Encargado") or "").strip(),
        "periodo": str(periodo or "").strip(),
        "anio": _anio_de_periodo(periodo),
        "descripcion": _buscar_descripcion(hoja),
    }


def leer_plan_inversion(contenido):
    """Lee un Excel de 'Solicitud de Fondos para proyectos de Inversión'."""
    hoja = _abrir(contenido)
    plan = _datos_generales(hoja)
    detalles = []
    for f in _leer_tabla(hoja):
        cantidad = _numero(f.get("cantidad")) or 0
        unitario = _numero(f.get("pre unitario") or f.get("precio unitario")) or 0
        detalles.append({
            "detalle": f["detalle"],
            "proveedor": str(f.get("proveedor") or ""),
            "proforma": str(f.get("proforma") or ""),
            "cantidad": cantidad,
            "precio_unitario": unitario,
            "subtotal": round(cantidad * unitario, 2),
        })
    if not detalles:
        raise ErrorExcel("El plan no tiene líneas de detalle.")
    plan["detalles"] = detalles
    plan["total"] = round(sum(d["subtotal"] for d in detalles), 2)
    return plan


def leer_informe_liquidacion(contenido):
    """Lee un Excel de 'Informe de liquidación de fondos municipales otorgados'."""
    hoja = _abrir(contenido)
    inf = _datos_generales(hoja)
    inf["monto_asignado"] = _numero(_buscar_etiqueta(hoja, "Monto asignado")) or 0
    detalles = []
    for f in _leer_tabla(hoja):
        requerido = _numero(f.get("requerido")) or 0
        asignado = _numero(f.get("asignado")) or 0
        detalles.append({
            "detalle": f["detalle"],
            "proveedor": str(f.get("proveedor") or ""),
            "factura": str(f.get("factura") or ""),
            "requerido": requerido,
            "asignado": asignado,
            "faltante": round(requerido - asignado, 2),
        })
    inf["detalles"] = detalles
    inf["total_aplicado"] = round(sum(d["asignado"] for d in detalles), 2)
    inf["sobrante"] = round(inf["monto_asignado"] - inf["total_aplicado"], 2)
    return inf
