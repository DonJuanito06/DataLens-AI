import os
import logging
import google.generativeai as genai
from dotenv import load_dotenv

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    logger.error("GEMINI_API_KEY no encontrada en el archivo .env")
    raise EnvironmentError("Falta GEMINI_API_KEY en el archivo .env")

genai.configure(api_key=api_key)

# ── CAMBIO CLAVE: Cambiar el string por el nombre oficial de producción ──
MODELO = "gemini-flash-latest" 

# Asegúrate de mantener la configuración de tokens amplia que configuramos antes:
generation_config = genai.GenerationConfig(
    temperature=0.3,
    max_output_tokens=4000, 
)

model = genai.GenerativeModel(
    model_name=MODELO,
    generation_config=generation_config,
)

def analizar_datos_con_ia(prompt: str) -> str:
    try:
        logger.info(f"Enviando petición a Gemini ({MODELO})...")
        response = model.generate_content(
            prompt,
            request_options={"timeout": 90}  # Ampliamos el tiempo de espera a 90s porque el modelo Pro analiza más a fondo
        )
        logger.info("Respuesta recibida con éxito.")
        return response.text
    except Exception as e:
        logger.error(f"Error al conectar con Gemini API: {str(e)}")
        raise e