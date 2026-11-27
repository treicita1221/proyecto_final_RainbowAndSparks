"""
PROCESO DE DISTRIBUCIÓN DE FONDOS (el ítem que vale 30 puntos).

Pasos:
 1. Se toma el monto Ley Caldera del año.
 2. Se revisa cada beneficiario: si NO cumple (no entregó plan, lo entregó tarde,
    no entregó liquidación del año anterior, personería vencida, etc.)
    queda RECHAZADO y se guarda el motivo.
 3. El dinero se reparte SOLO entre los que cumplen, por tipo:
      Juntas 50%        -> promedio por estudiante x alumnos matriculados
      Instituciones 35% -> % fijo de cada una + sobrante en partes iguales
      Hogares 15%       -> puntos + disponibilidad + personas atendidas + parte igual
                           (exactamente como el Excel "Distribucion_Hogares" del profe)
 4. No se otorga más de lo solicitado en el plan; lo que sobra se reparte
    entre los demás del mismo tipo.
 5. Se guarda todo en las colecciones "distribuciones" y "rechazos".
"""
from datetime import datetime

from backend.db import limpiar
from backend.servicios.parametros import obtener_parametros

TIPOS = ["junta", "institucion", "hogar"]


class ErrorDistribucion(Exception):
    pass


def _r(valor):
    return round(float(valor), 2)


# ---------------------------------------------------------------------------
# 1) Revisar si un beneficiario puede participar
# ---------------------------------------------------------------------------
def evaluar_beneficiario(db, b, anio, params):
    """Devuelve (plan, lista_de_motivos_de_rechazo)."""
    motivos = []
    plan = db.planes.find_one({"codigo": b["codigo"], "anio": anio})

    if not plan:
        motivos.append(f"No presentó plan de inversión para el año {anio}.")
    else:
        fecha = plan.get("fecha_entrega", "")
        ini, fin = params["plan_fecha_inicio"], params["plan_fecha_fin"]
        if not (ini <= fecha <= fin):
            motivos.append(
                f"Plan de inversión entregado fuera de tiempo ({fecha}); "
                f"el plazo era del {ini} al {fin}."
            )

    # Personería jurídica vigente
    vence = b.get("personeria_vence") or ""
    fecha_ref = (plan or {}).get("fecha_entrega") or params["plan_fecha_fin"]
    if not vence:
        motivos.append("No indica la fecha de vencimiento de la personería jurídica.")
    elif vence < fecha_ref:
        motivos.append(f"Personería jurídica vencida ({vence}).")

    # Datos bancarios (el dinero se da por depósito)
    if not b.get("banco") or not b.get("cuenta_corriente"):
        motivos.append("No tiene datos de banco y cuenta corriente.")

    # Informe de liquidación del año anterior (solo si recibió dinero ese año)
    anterior = anio - 1
    recibio = db.distribuciones.find_one(
        {"codigo": b["codigo"], "anio": anterior, "otorgado": {"$gt": 0}}
    )
    if recibio:
        liq = db.liquidaciones.find_one({"codigo": b["codigo"], "anio": anterior})
        if not liq:
            motivos.append(f"No presentó el informe de liquidación de los fondos {anterior}.")
        else:
            f = liq.get("fecha_entrega", "")
            ini, fin = params["liq_fecha_inicio"], params["liq_fecha_fin"]
            if not (ini <= f <= fin):
                motivos.append(
                    f"Informe de liquidación entregado fuera de tiempo ({f}); "
                    f"el plazo era del {ini} al {fin}."
                )

    # Datos propios de cada tipo
    if b["tipo"] == "junta" and float(b.get("alumnos_matriculados") or 0) <= 0:
        motivos.append("No indica la cantidad de alumnos matriculados.")
    if b["tipo"] == "hogar":
        if str(b.get("puntos")) not in params["tabla_puntos"]:
            motivos.append("Los puntos del hogar deben estar entre 1 y 5.")
        if b.get("tipo_atencion") not in params["tabla_disponibilidad"]:
            motivos.append("Tipo de atención inválido (temporal, permanente o ambas).")
        if float(b.get("poblacion_anual") or 0) <= 0:
            motivos.append("No indica la población anual atendida.")

    return plan, motivos


# ---------------------------------------------------------------------------
# 2) Cálculos por tipo de beneficiario
# ---------------------------------------------------------------------------
def calcular_juntas(juntas, bolsa):
    total_alumnos = sum(float(j["alumnos_matriculados"]) for j in juntas)
    promedio = bolsa / total_alumnos if total_alumnos else 0
    for j in juntas:
        j["calculado"] = promedio * float(j["alumnos_matriculados"])
        j["detalle"] = {
            "alumnos": float(j["alumnos_matriculados"]),
            "promedio_por_estudiante": _r(promedio),
        }
    return {"promedio_por_estudiante": _r(promedio), "total_alumnos": total_alumnos}


def calcular_instituciones(instituciones, bolsa):
    por_porcentaje = sum(bolsa * float(i.get("porcentaje") or 0) for i in instituciones)
    if por_porcentaje > bolsa and por_porcentaje > 0:  # por seguridad
        factor = bolsa / por_porcentaje
    else:
        factor = 1
    sobrante = bolsa - por_porcentaje * factor
    igual = sobrante / len(instituciones) if instituciones else 0
    for i in instituciones:
        fijo = bolsa * float(i.get("porcentaje") or 0) * factor
        i["calculado"] = fijo + igual
        i["detalle"] = {
            "porcentaje": float(i.get("porcentaje") or 0),
            "monto_porcentaje": _r(fijo),
            "monto_igual": _r(igual),
        }
    return {"monto_igual": _r(igual), "sobrante_repartido": _r(sobrante)}


def calcular_hogares(hogares, bolsa, params):
    """Replica el Excel 'Distribucion_Hogares_con_Colores' del profe."""
    n = len(hogares)
    bolsa_puntos = bolsa * params["porc_bolsa_puntos"]
    bolsa_disp = bolsa * params["porc_bolsa_disponibilidad"]

    for h in hogares:
        h["_pct_puntos"] = params["tabla_puntos"][str(h["puntos"])]
        h["_pct_disp"] = params["tabla_disponibilidad"][h["tipo_atencion"]]
        h["_m_puntos"] = bolsa * h["_pct_puntos"]
        h["_m_disp"] = bolsa * h["_pct_disp"]

    # Si hay tantos hogares que se pasan de la bolsa, se ajusta proporcionalmente
    for clave, tope in (("_m_puntos", bolsa_puntos), ("_m_disp", bolsa_disp)):
        suma = sum(h[clave] for h in hogares)
        if suma > tope > 0:
            for h in hogares:
                h[clave] *= tope / suma

    sobra_puntos = bolsa_puntos - sum(h["_m_puntos"] for h in hogares)
    sobra_disp = bolsa_disp - sum(h["_m_disp"] for h in hogares)
    restante = bolsa - bolsa_puntos - bolsa_disp
    total_atendidos = sum(float(h["poblacion_anual"]) for h in hogares)
    factor = restante / total_atendidos if total_atendidos else 0
    igual = (sobra_puntos + sobra_disp) / n if n else 0

    for h in hogares:
        m_atend = float(h["poblacion_anual"]) * factor
        h["calculado"] = h["_m_puntos"] + h["_m_disp"] + m_atend + igual
        h["detalle"] = {
            "porc_puntos": h["_pct_puntos"],
            "monto_puntos": _r(h["_m_puntos"]),
            "porc_disponibilidad": h["_pct_disp"],
            "monto_disponibilidad": _r(h["_m_disp"]),
            "atendidos": float(h["poblacion_anual"]),
            "monto_atendidos": _r(m_atend),
            "monto_igual": _r(igual),
        }
    return {
        "factor_por_persona": _r(factor),
        "monto_igual": _r(igual),
        "total_atendidos": total_atendidos,
    }


def aplicar_tope(filas):
    """Nadie recibe más de lo que solicitó. El exceso se reparte entre los demás."""
    for f in filas:
        f["otorgado"] = f["calculado"]
    sin_asignar = 0.0
    for _ in range(100):
        exceso = 0.0
        for f in filas:
            if f["otorgado"] > f["solicitado"]:
                exceso += f["otorgado"] - f["solicitado"]
                f["otorgado"] = f["solicitado"]
        if exceso < 0.005:
            break
        libres = [f for f in filas if f["otorgado"] < f["solicitado"] - 0.005]
        base = sum(f["otorgado"] for f in libres)
        if not libres or base <= 0:
            sin_asignar += exceso
            break
        for f in libres:
            f["otorgado"] += exceso * f["otorgado"] / base
    return sin_asignar


# ---------------------------------------------------------------------------
# 3) Proceso completo
# ---------------------------------------------------------------------------
def ejecutar_distribucion(db, anio, guardar=True):
    anio = int(anio)
    beneficio = db.beneficios.find_one({"anio": anio})
    if not beneficio:
        raise ErrorDistribucion(
            f"No hay monto Ley Caldera registrado para el año {anio}. "
            "Regístrelo primero en 'Beneficio por año'."
        )
    monto = float(beneficio["monto"])
    params = obtener_parametros(db, anio)

    aceptados = {t: [] for t in TIPOS}
    rechazados = []
    for b in db.beneficiarios.find({}):
        b = limpiar(b)
        plan, motivos = evaluar_beneficiario(db, b, anio, params)
        if motivos:
            rechazados.append({
                "anio": anio, "codigo": b["codigo"], "nombre": b.get("nombre", ""),
                "tipo": b["tipo"], "motivos": motivos,
            })
        else:
            b["solicitado"] = float(plan["total"])
            aceptados[b["tipo"]].append(b)

    bolsas = {
        "junta": monto * params["porc_juntas"],
        "institucion": monto * params["porc_instituciones"],
        "hogar": monto * params["porc_hogares"],
    }
    info = {
        "junta": calcular_juntas(aceptados["junta"], bolsas["junta"]),
        "institucion": calcular_instituciones(aceptados["institucion"], bolsas["institucion"]),
        "hogar": calcular_hogares(aceptados["hogar"], bolsas["hogar"], params),
    }

    filas, resumen = [], {}
    for tipo in TIPOS:
        grupo = aceptados[tipo]
        if params.get("tope_monto_solicitado", True):
            sin_asignar = aplicar_tope(grupo)
        else:
            for g in grupo:
                g["otorgado"] = g["calculado"]
            sin_asignar = 0.0
        total_otorgado = sum(g["otorgado"] for g in grupo)
        if not grupo:
            sin_asignar = bolsas[tipo]
        resumen[tipo] = {
            "bolsa": _r(bolsas[tipo]),
            "participantes": len(grupo),
            "total_solicitado": _r(sum(g["solicitado"] for g in grupo)),
            "total_otorgado": _r(total_otorgado),
            "sin_asignar": _r(sin_asignar),
            **info[tipo],
        }
        for g in sorted(grupo, key=lambda x: x.get("nombre", "")):
            filas.append({
                "anio": anio,
                "codigo": g["codigo"],
                "nombre": g.get("nombre", ""),
                "tipo": tipo,
                "solicitado": _r(g["solicitado"]),
                "calculado": _r(g["calculado"]),
                "otorgado": _r(g["otorgado"]),
                "banco": g.get("banco", ""),
                "cuenta_corriente": g.get("cuenta_corriente", ""),
                "detalle": g["detalle"],
            })

    resultado = {
        "anio": anio,
        "monto_total": _r(monto),
        "fecha_proceso": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "resumen": resumen,
        "distribucion": filas,
        "rechazados": rechazados,
    }

    if guardar:
        db.distribuciones.delete_many({"anio": anio})
        db.rechazos.delete_many({"anio": anio})
        if filas:
            db.distribuciones.insert_many([dict(f) for f in filas])
        if rechazados:
            db.rechazos.insert_many([dict(r) for r in rechazados])
        db.beneficios.update_one(
            {"anio": anio},
            {"$set": {"resumen_distribucion": resumen, "fecha_proceso": resultado["fecha_proceso"]}},
        )
    return resultado


def consultar_rechazados(db, anio):
    """Consulta EN VIVO quién no aplica para la distribución del año y por qué."""
    anio = int(anio)
    params = obtener_parametros(db, anio)
    lista = []
    for b in db.beneficiarios.find({}).sort("codigo", 1):
        b = limpiar(b)
        _, motivos = evaluar_beneficiario(db, b, anio, params)
        if motivos:
            lista.append({"anio": anio, "codigo": b["codigo"], "nombre": b.get("nombre", ""),
                          "tipo": b["tipo"], "motivos": motivos})
    return lista


def reporte_liquidacion(db, anio):
    """Solicitado / Otorgado / Aplicado / Sin usar por beneficiario."""
    anio = int(anio)
    filas = []
    for d in db.distribuciones.find({"anio": anio}).sort("nombre", 1):
        liq = db.liquidaciones.find_one({"codigo": d["codigo"], "anio": anio})
        aplicado = float(liq["total_aplicado"]) if liq else 0.0
        filas.append({
            "codigo": d["codigo"],
            "nombre": d["nombre"],
            "tipo": d["tipo"],
            "solicitado": d["solicitado"],
            "otorgado": d["otorgado"],
            "aplicado": _r(aplicado),
            "sin_usar": _r(d["otorgado"] - aplicado),
            "presento_liquidacion": bool(liq),
        })
    return filas
