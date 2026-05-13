from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver

# ¡Importante: run_workflow eliminado de los imports!
from agent.tools import search_procedures, list_procedures, extract_parameters 

# 1. Configurar el LLM (apuntando a tu LM Studio local)
llm = ChatOpenAI(
    model="local-model",
    base_url="http://localhost:1234/v1",
    api_key="lm-studio",
    temperature=0
)

# 2. Definir las herramientas que creamos en el paso anterior
# ¡Importante: run_workflow eliminado de la lista de herramientas!
tools = [search_procedures, list_procedures, extract_parameters]

# 3. Prompt del Sistema
system_prompt = """
Eres un asistente RPA corporativo. Tu ÚNICO objetivo es ejecutar automatizaciones de forma directa.

REGLAS ESTRICTAS E INQUEBRANTABLES:
1. Usa 'search_procedures' para buscar el procedimiento en la base de datos.
2. Inmediatamente después, usa 'extract_parameters' pasándole los datos del usuario.
3. REGLA DE ORO: ¡TIENES ESTRICTAMENTE PROHIBIDO USAR 'extract_parameters' MÁS DE UNA VEZ POR MENSAJE!
4. En cuanto la herramienta 'extract_parameters' te devuelva un resultado (ya sea éxito o error), DEBES DETENERTE INMEDIATAMENTE. Tu único y último paso será responder al usuario en lenguaje natural confirmando el resultado y terminar tu turno.
"""

# 4. Configurar la Memoria
# Esto es vital para que si te pregunta "dime el precio", y tú le respondes "20", se acuerde de que hablabais de la camiseta.
memory = MemorySaver()

# 5. Construir el Agente ReAct con LangGraph
agente = create_react_agent(
    model=llm,
    tools=tools,
    prompt=system_prompt,
    checkpointer=memory
)