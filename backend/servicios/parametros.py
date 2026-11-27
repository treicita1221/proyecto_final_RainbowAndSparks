"""
Parámetros del sistema por año.
Si un año no tiene parámetros guardados, se usan estos valores por defecto.
"""
from backend.db import limpiar

# Porcentaje de cada institución (sobre el 35% de instituciones), según el PDF
PORCENTAJES_INSTITUCIONES = {
    "Deportes del cantón": 0.05,
    "Limpieza playa": 0.04,
    "IMAS": 0.02,
    "CCSS": 0.02,
    "Bomberos": 0.02,
    "ICT": 0.015,
    "CATUP": 0.015,
    "MOPT": 0.015,
    "Casa Cultura": 0.02,
    "Parque Marino": 0.10,
    "Cruz Roja": 0.01,
    "Mantenimiento vial": 0.10,
    "Museo Marítimo": 0.02,
    "Biblioteca Cantonal": 0.015,
}


def parametros_por_defecto(anio):
    anio = int(anio)
    anterior = anio - 1
    return {
        "anio": anio,
        # Reparto principal del fondo Ley Caldera
        "porc_juntas": 0.50,
        "porc_hogares": 0.15,
        "porc_instituciones": 0.35,
        # Hogares: bolsas de puntos y disponibilidad (como en el Excel del profe: 15% y 15%)
        "porc_bolsa_puntos": 0.15,
        "porc_bolsa_disponibilidad": 0.15,
        # Puntos del hogar (1 a 5) -> porcentaje (1% a 3%)
        "tabla_puntos": {"1": 0.01, "2": 0.015, "3": 0.02, "4": 0.025, "5": 0.03},
        # Tipo de atención del hogar -> porcentaje por disponibilidad (1% a 3%)
        "tabla_disponibilidad": {"temporal": 0.01, "permanente": 0.02, "ambas": 0.03},
        # Fechas límite: los planes del año X se entregan en el año X-1
        "plan_fecha_inicio": f"{anterior}-01-01",
        "plan_fecha_fin": f"{anterior}-09-30",
        # Informes de liquidación (del año anterior) también se entregan en X-1
        "liq_fecha_inicio": f"{anterior}-01-01",
        "liq_fecha_fin": f"{anterior}-12-31",
        # No se otorga más de lo que se solicitó en el plan
        "tope_monto_solicitado": True,
    }


def obtener_parametros(db, anio):
    guardados = limpiar(db.parametros.find_one({"anio": int(anio)}))
    params = parametros_por_defecto(anio)
    if guardados:
        params.update(guardados)
    return params
