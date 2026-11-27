"""
Servidor de la API REST (HTTP 1.1) con Flask + flask_cors.
"""
from flask import Flask, jsonify
from flask_cors import CORS
from pymongo.errors import PyMongoError

from backend.db import get_db, set_db
from backend.rutas import beneficiarios, configuracion, documentos, procesos


def create_app(db=None):
    app = Flask(__name__)
    app.json.ensure_ascii = False      # para que las tildes se vean bien
    app.json.sort_keys = False
    CORS(app)                          # permite que otros programas llamen la API

    if db is not None:
        set_db(db)

    app.register_blueprint(beneficiarios.bp)
    app.register_blueprint(configuracion.bp)
    app.register_blueprint(documentos.bp)
    app.register_blueprint(procesos.bp)

    @app.get("/api/estado")
    def estado():
        try:
            get_db().command("ping")
            return jsonify({"api": "ok", "mongodb": "ok"})
        except PyMongoError as e:
            return jsonify({"api": "ok", "mongodb": f"ERROR: {e}"}), 500

    @app.errorhandler(PyMongoError)
    def error_mongo(e):
        return jsonify({"error": f"Problema con MongoDB: {e}. ¿Está encendido MongoDB?"}), 500

    @app.errorhandler(404)
    def no_encontrado(e):
        return jsonify({"error": "Ruta no encontrada."}), 404

    return app
