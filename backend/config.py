"""
Configuración general del proyecto.
Si su MongoDB está en otra dirección, cambien MONGO_URI aquí.
"""
import os

# Dirección del servidor de MongoDB (la que aparece en MongoDB Compass)
MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017")

# Nombre de la base de datos que se va a crear
DB_NAME = os.environ.get("DB_NAME", "ley_caldera")

# Puerto donde corre la API de Flask
API_HOST = "127.0.0.1"
API_PORT = 5000
