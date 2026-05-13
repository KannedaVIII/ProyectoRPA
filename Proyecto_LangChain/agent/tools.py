import json
import re
import time
from langchain_openai import ChatOpenAI
from langchain.tools import tool
from langchain_community.vectorstores import Chroma
from langchain_openai import OpenAIEmbeddings
from playwright.sync_api import sync_playwright

# 1. Configuración de Embeddings (Parche para LM Studio incluido)
embeddings = OpenAIEmbeddings(
    openai_api_base="http://localhost:1234/v1",
    openai_api_key="lm-studio",
    check_embedding_ctx_length=False
)

# 2. Conexión a la Base de Datos (Ruta corregida para ejecución desde la raíz)
db = Chroma(persist_directory="chroma_db", embedding_function=embeddings)

# 3. LLM específico para la extracción de datos (Temperatura 0 para precisión)
llm_extractor = ChatOpenAI(
    model="local-model", 
    base_url="http://localhost:1234/v1",
    api_key="lm-studio",
    temperature=0 
)

# =====================================================================
# FUNCIÓN INTERNA: Ejecución de RPA con Playwright
# (No tiene decorador @tool para que la IA no la llame por error)
# =====================================================================
def run_workflow_internal(procedimiento_id: str, parametros: dict) -> str:
    print(f"\n[🔧 RPA] Iniciando Playwright para el ID: {procedimiento_id}")
    
    # Recuperamos el workflow desde la base de datos
    resultados = db.get()
    workflow_json = None
    
    if resultados and resultados.get('metadatas'):
        for meta in resultados['metadatas']:
            wf = json.loads(meta["workflow_json"])
            if wf['id'] == procedimiento_id:
                workflow_json = wf
                break
                
    if not workflow_json:
        return f"Error: No se encontró el procedimiento '{procedimiento_id}' en la BD."

    url = workflow_json.get("url", "http://localhost:8080")
    start_time = time.time()
    ultimo_texto = ""
    
    try:
        with sync_playwright() as p:
            # headless=False permite ver el navegador en acción
            browser = p.chromium.launch(headless=False) 
            page = browser.new_page()
            page.goto(url)
            
            for step in workflow_json['steps']:
                tipo = step['type']
                valor_step = step.get('value', '')
                
                # Renderizar placeholders {{campo}}
                if isinstance(valor_step, str) and valor_step.startswith('{{') and valor_step.endswith('}}'):
                    clave = valor_step.strip('{}')
                    valor_step = str(parametros.get(clave, ''))
                    
                # Ejecución de acciones
                if tipo == "type":
                    selector = step['target']['value']
                    page.fill(selector, valor_step)
                
                elif tipo == "select":
                    selector = step['target']['value']
                    page.select_option(selector, valor_step)
                
                elif tipo == "click":
                    selector = step['target']['value']
                    page.click(selector)
                
                elif tipo == "wait":
                    ms = step.get('ms', 1000)
                    page.wait_for_timeout(ms)
                
                elif tipo == "wait_for_text":
                    selector = step['target']['value']
                    texto_esperado = step.get('contains', '')
                    page.wait_for_selector(f"{selector}:has-text('{texto_esperado}')", timeout=5000)
                    ultimo_texto = texto_esperado
            
            # Pausa dramática de 3 segundos para que se vea el resultado en el vídeo explicativo
            page.wait_for_timeout(3000)
            browser.close()
            
        duracion = round(time.time() - start_time, 2)
        return f"EJECUCIÓN OK. Duración: {duracion}s. Último texto observado: '{ultimo_texto}'"
        
    except Exception as e:
        return f"EJECUCIÓN KO. Error: {str(e)}"


# =====================================================================
# HERRAMIENTAS (TOOLS) DISPONIBLES PARA EL AGENTE
# =====================================================================

@tool
def search_procedures(consulta: str) -> str:
    """
    Busca procedimientos en la base de datos vectorial. 
    Úsala para obtener el ID y el esquema de parámetros necesario.
    """
    print(f"\n[🔧 TOOL] Buscando en ChromaDB: {consulta}")
    resultados = db.similarity_search_with_score(consulta, k=2)
    
    if not resultados:
        return "No se encontraron procedimientos relacionados."
    
    respuesta = []
    for doc, score in resultados:
        meta = doc.metadata
        wf = json.loads(meta["workflow_json"])
        info = (
            f"ID: {wf['id']}\n"
            f"Título: {wf['titulo']}\n"
            f"Esquema requerido: {json.dumps(wf['param_schema'])}\n"
            f"---"
        )
        respuesta.append(info)
    return "\n".join(respuesta)

@tool
def list_procedures() -> str:
    """Muestra todos los procedimientos disponibles en el sistema."""
    print(f"\n[🔧 TOOL] Listando procedimientos...")
    resultados = db.get()
    if not resultados or not resultados.get('metadatas'):
        return "Sistema vacío."
    
    respuesta = ["Disponibles:"]
    for meta in resultados['metadatas']:
        wf = json.loads(meta["workflow_json"])
        respuesta.append(f"- {wf['id']}: {wf['titulo']}")
    return "\n".join(respuesta)

@tool
def extract_parameters(peticion_usuario: str, param_schema: str, procedimiento_id: str) -> str:
    """
    Extrae los datos de la petición y LANZA AUTOMÁTICAMENTE el procedimiento RPA.
    Es el último paso necesario.
    """
    print(f"\n[🔧 TOOL] Extrayendo datos...")
    
    prompt = f"""
    Extrae un objeto JSON basado en este esquema: {param_schema}
    De la siguiente petición: "{peticion_usuario}"
    Respuesta: Solo el JSON, sin charla.
    """
    
    res = llm_extractor.invoke(prompt)
    contenido = res.content
    print(f"[🤖 LLM] Respuesta cruda: {contenido}")

    # Lógica del "Cazador de JSON" para limpiar charla innecesaria
    inicio = contenido.find('{')
    fin = contenido.rfind('}')
    
    if inicio != -1 and fin != -1:
        json_str = contenido[inicio:fin+1]
        try:
            parametros = json.loads(json_str)
            print(f"[🔧 TOOL] Parámetros listos: {parametros}")
            
            # Llamada directa al motor RPA
            resultado_rpa = run_workflow_internal(procedimiento_id, parametros)
            return f"Resultado final: {resultado_rpa}"
            
        except json.JSONDecodeError:
            return "Error: No se pudo procesar el JSON generado por la IA."
    else:
        return "Error: La IA no generó un formato de datos válido."