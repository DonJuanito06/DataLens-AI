import sys
import os

# Añadimos la carpeta backend al camino del sistema para que Azure encuentre los módulos
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

# Importamos la app de Flask desde tu main.py dentro de la carpeta backend
from backend.main import app

if __name__ == "__main__":
    app.run()