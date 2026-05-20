import os
import logging
from flask import Flask, request, jsonify
from flask_cors import CORS
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests
from dotenv import load_dotenv

from procesador import procesar_excel_albergue
from gemini_ia import analizar_datos_con_ia

# ── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

# ── Cargar variables de entorno ──────────────────────────────────────────────
# Carga el archivo .env ubicado en la raíz del proyecto (un nivel arriba de /backend)
load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")

# ── App Configuration ─────────────────────────────────────────────────────────
app = Flask(__name__)
CORS(app)

# ── Prompts ───────────────────────────────────────────────────────────────────
PROMPTS = {
    "poblacional": """
Eres un experto en SOCIOLOGÍA y DEMOGRAFÍA que trabaja con datos de albergues o refugios.

DATOS DEL ARCHIVO:
{resumen}

TU TAREA:
Analiza exclusivamente el perfil de la población albergada. Incluye:
1. PERFIL DEMOGRAFICO: distribución por edad, género y nacionalidad.
2. CASOS SOCIALES RELEVANTES: situaciones de vulnerabilidad detectadas (menores, personas mayores, familias, etc.).
3. TENDENCIAS O PATRONES: grupos predominantes o ausencias notables.
4. RECOMENDACIONES: acciones sociales prioritarias basadas en los datos.

FORMATO DE RESPUESTA (obligatorio):
- Responder obligatoriamente en IDIOMA ESPAÑOL.
- Sin asteriscos, sin almohadillas (#), sin markdown.
- Usar párrafos claros, limpios y bien estructurados.
- Si un dato no está disponible en el archivo, indícalo explícitamente.
""",

    "financiero": """
Eres un experto en ADMINISTRACIÓN FINANCIERA y AUDITORÍA de entidades sin fines de lucro y albergues.

DATOS DEL ARCHIVO:
{resumen}

TU TAREA:
Analiza la situación financiera y sostenibilidad del albergue. Incluye:
1. BALANCE GENERAL: resumen de los principales ingresos y gastos identificados.
2. ALERTAS CRÍTICAS: irregularidades, déficits o gastos excesivos/atípicos.
3. EFICIENCIA DE RECURSOS: evaluación de si los recursos están bien distribuidos.
4. RECOMENDACIONES FINANCIERAS: estrategias concretas de ahorro, optimización o recaudación de fondos.

FORMATO DE RESPUESTA (obligatorio):
- Responder obligatoriamente en IDIOMA ESPAÑOL.
- Sin asteriscos, sin almohadillas (#), sin markdown.
- Usar párrafos claros, limpios y bien estructurados.
- Si un dato no está disponible en el archivo, indícalo explícitamente.
"""
}

# ── Rutas de la API ───────────────────────────────────────────────────────────

@app.route('/analizar', methods=['POST'])
def analizar():
    # 1. VALIDACIÓN DEL TOKEN DE GOOGLE
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        logger.warning("Intento de acceso sin cabecera de autorización o formato incorrecto.")
        return jsonify({"error": "No autorizado. Inicie sesión con Google primero."}), 401
    
    # Extraer la cadena de texto del token (quitando la palabra 'Bearer ')
    token = auth_header.split(' ')[1]
    
    try:
        # Se verifica matemáticamente si el token es legítimo y corresponde a tu Client ID
        idinfo = id_token.verify_oauth2_token(token, google_requests.Request(), GOOGLE_CLIENT_ID)
        
        # Guardamos los datos del usuario autenticado por si los necesitas en el futuro (ej. bases de datos)
        correo_usuario = idinfo.get('email')
        nombre_usuario = idinfo.get('name')
        logger.info(f"Usuario autenticado con éxito: {nombre_usuario} ({correo_usuario})")
        
    except ValueError as auth_error:
        logger.error(f"Error de autenticación con Google: {str(auth_error)}")
        return jsonify({"error": "Token de autenticación inválido o expirado."}), 401


    # 2. PROCESAMIENTO HABITUAL DE LA SOLICITUD
    if 'file' not in request.files:
        return jsonify({"error": "No se envió ningún archivo en la petición."}), 400

    archivo = request.files['file']
    if archivo.filename == '':
        return jsonify({"error": "El archivo no tiene nombre."}), 400

    contexto = request.form.get('contexto', 'poblacional').strip().lower()
    if contexto not in PROMPTS:
        return jsonify({"error": f"Contexto '{contexto}' no válido. Usa 'poblacional' o 'financiero'."}), 400

    logger.info(f"Procesando solicitud de {nombre_usuario} | archivo: {archivo.filename} | contexto: {contexto}")

    try:
        # 1. Procesar el Excel utilizando el script procesador.py
        datos_json, resumen_texto = procesar_excel_albergue(archivo)

        # 2. Construir el prompt inyectando los datos analizados
        prompt = PROMPTS[contexto].format(resumen=resumen_texto)

        # 3. Consumir la API de Gemini mediante gemini_ia.py
        analisis = analizar_datos_con_ia(prompt)

        # 4. Responder exitosamente al Frontend incorporando datos útiles adicionales
        return jsonify({
            "status": "success",
            "contexto": contexto,
            "data": datos_json,
            "analysis": analisis,
            "usuario": nombre_usuario
        })

    except Exception as e:
        logger.error(f"Error no controlado durante el análisis: {str(e)}")
        return jsonify({"error": str(e)}), 500


@app.route('/ping', methods=['GET'])
def ping():
    """Ruta simple de diagnóstico para comprobar que el backend responda."""
    return jsonify({"status": "ok", "mensaje": "Servidor DataLens activo"}), 200


# ── Inicio de la Aplicación ───────────────────────────────────────────────────
if __name__ == '__main__':
    # Se ejecuta localmente en el puerto 5000
    app.run(debug=True, port=5000)