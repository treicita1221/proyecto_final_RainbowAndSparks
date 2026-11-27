"""
Conexión a MongoDB.

Colecciones (tablas) que usa el sistema:
    beneficiarios   -> juntas, instituciones y hogares (campo "tipo")
    parametros      -> porcentajes y fechas límite, un documento por año
    beneficios      -> monto Ley Caldera recibido por año
    planes          -> planes de inversión cargados desde Excel
    liquidaciones   -> informes de liquidación cargados desde Excel
    distribuciones  -> resultado del reparto de dinero por año
    rechazos        -> beneficiarios que no participaron y el por qué
"""
from pymongo import MongoClient, ASCENDING

from backend.config import MONGO_URI, DB_NAME

_db = None


def get_db():
    """Devuelve la base de datos (se conecta la primera vez)."""
    global _db
    if _db is None:
        cliente = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
        _db = cliente[DB_NAME]
        crear_indices(_db)
    return _db


def set_db(db):
    """Permite usar otra base (se usa en las pruebas)."""
    global _db
    _db = db
    crear_indices(_db)


def crear_indices(db):
    """Evita datos repetidos (por ejemplo, dos juntas con el mismo código)."""
    db.beneficiarios.create_index([("codigo", ASCENDING)], unique=True)
    db.parametros.create_index([("anio", ASCENDING)], unique=True)
    db.beneficios.create_index([("anio", ASCENDING)], unique=True)
    db.planes.create_index([("codigo", ASCENDING), ("anio", ASCENDING)], unique=True)
    db.liquidaciones.create_index([("codigo", ASCENDING), ("anio", ASCENDING)], unique=True)
    db.distribuciones.create_index([("anio", ASCENDING), ("codigo", ASCENDING)], unique=True)
    db.rechazos.create_index([("anio", ASCENDING), ("codigo", ASCENDING)], unique=True)


def limpiar(doc):
    """Quita el _id de Mongo para poder mandarlo como JSON."""
    if doc is None:
        return None
    doc = dict(doc)
    doc.pop("_id", None)
    return doc
