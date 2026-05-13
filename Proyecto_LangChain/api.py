from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uuid

# Importamos el agente que creamos con LangGraph en el paso anterior
from agent.agent import agente

# Inicializamos la aplicación FastAPI
app = FastAPI(title="API del Agente RPA", description="Puente entre la UI MAUI/Blazor y el Agente LangGraph")

# 1. Definimos el esquema de entrada (Lo que nos enviará la UI)
class ChatRequest(BaseModel):
    mensaje: str
    # El thread_id es VITAL para la memoria. La UI debe guardar este ID y enviarlo en cada mensaje.
    thread_id: str | None = None 

# 2. Definimos el esquema de salida (Lo que le devolveremos a la UI)
class ChatResponse(BaseModel):
    respuesta: str
    thread_id: str

# 3. Creamos el endpoint (La URL a la que llamará MAUI/Blazor)
@app.post("/chat", response_model=ChatResponse)
def hablar_con_agente(request: ChatRequest):
    try:
        # Si es el primer mensaje y la UI no envía un thread_id, creamos uno nuevo
        hilo = request.thread_id if request.thread_id else str(uuid.uuid4())
        
        # Configuramos la memoria del agente LangGraph para este hilo exacto
        config = {"configurable": {"thread_id": hilo}}
        
        # Invocamos al agente con el mensaje del usuario
        # Usamos invoke() en lugar de stream() porque para la API web queremos devolver la respuesta final de golpe
        resultado = agente.invoke({"messages": [("user", request.mensaje)]}, config)
        
        # Extraemos el contenido del último mensaje generado por el agente
        mensaje_final = resultado["messages"][-1].content
        
        return ChatResponse(respuesta=mensaje_final, thread_id=hilo)
        
    except Exception as e:
        # Si algo falla en el razonamiento o en el RPA, devolvemos un error HTTP limpio
        raise HTTPException(status_code=500, detail=str(e))

# Nota para la ejecución:
# Para levantar este servidor, debes escribir en la consola:
# uvicorn api:app --reload --port 8000