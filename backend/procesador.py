import pandas as pd
import logging

logger = logging.getLogger(__name__)

# Máximo de filas que se envían a la IA en el resumen
MAX_FILAS_IA = 60

def _seleccionar_hoja_principal(dict_hojas: dict) -> tuple[str, pd.DataFrame]:
    """Selecciona la hoja con más datos no vacíos."""
    nombre = max(dict_hojas, key=lambda x: dict_hojas[x].dropna(how='all').shape[0])
    return nombre, dict_hojas[nombre]

def _limpiar_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Limpieza estándar del DataFrame."""
    df = df.dropna(how='all').dropna(axis=1, how='all').reset_index(drop=True)
    df.columns = [str(c).strip() for c in df.columns]
    # Rellenar NaN con string vacío para evitar 'nan' en el texto
    df = df.fillna("")
    return df

def _generar_resumen_texto(df: pd.DataFrame, nombre_hoja: str) -> str:
    """
    Construye un resumen compacto para la IA:
    - Metadata (filas totales, columnas, tipos)
    - Muestra de filas
    Evita enviar tablas enormes que consumen tokens innecesariamente.
    """
    total_filas = len(df)
    columnas = list(df.columns)
    muestra = df.head(MAX_FILAS_IA)

    resumen = (
        f"HOJA: {nombre_hoja}\n"
        f"TOTAL DE FILAS: {total_filas}\n"
        f"COLUMNAS ({len(columnas)}): {', '.join(columnas)}\n\n"
        f"MUESTRA DE DATOS (primeras {min(MAX_FILAS_IA, total_filas)} filas):\n"
        f"{muestra.to_string(index=False)}\n"
    )
    return resumen

def procesar_excel_albergue(archivo_storage) -> tuple[list, str]:
    """
    Lee el Excel, elige la hoja principal, limpia y devuelve:
    - datos_json: lista de dicts con las primeras 10 filas (para el frontend)
    - resumen_texto: texto compacto para enviar a la IA
    """
    try:
        logger.info("Leyendo archivo Excel...")
        dict_hojas = pd.read_excel(archivo_storage, sheet_name=None)

        if not dict_hojas:
            raise ValueError("El archivo Excel está vacío o no tiene hojas válidas.")

        nombre_hoja, df_raw = _seleccionar_hoja_principal(dict_hojas)
        logger.info(f"Hoja seleccionada: '{nombre_hoja}' ({df_raw.shape[0]} filas, {df_raw.shape[1]} columnas)")

        df = _limpiar_dataframe(df_raw)

        if df.empty:
            raise ValueError(f"La hoja '{nombre_hoja}' no contiene datos utilizables.")

        # JSON para el frontend (solo las primeras 10 filas)
        datos_json = df.head(10).to_dict(orient='records')

        # Resumen compacto para la IA
        resumen_texto = _generar_resumen_texto(df, nombre_hoja)

        logger.info(f"Procesamiento completado. Enviando {len(resumen_texto)} caracteres a la IA.")
        return datos_json, resumen_texto

    except Exception as e:
        logger.error(f"Error al procesar Excel: {type(e).__name__}: {str(e)}")
        raise Exception(f"Error al procesar el archivo Excel: {str(e)}")
