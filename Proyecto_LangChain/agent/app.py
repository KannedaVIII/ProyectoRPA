import uuid
from agent import agente

def iniciar_chat():
    print("Bienvenido al Agente RPA. Escribe 'salir' para terminar.")
    
    # Creamos un ID de sesión fijo para que el agente recuerde toda la conversación de esta sesión [cite: 59]
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    
    while True:
        peticion = input("\n🧑‍💻 Tú: ")
        if peticion.lower() in ['salir', 'exit', 'quit']:
            print("¡Hasta luego!")
            break
            
        print("🤖 Procesando...\n")
        
        # Invocamos al agente usando agent.stream para ver la observabilidad (trazas) que pide la rúbrica [cite: 77]
        eventos = agente.stream({"messages": [("user", peticion)]}, config)
        
        for event in eventos:
            # Observabilidad: Mostrar las tools invocadas [cite: 63, 77]
            if "tools" in event:
                for mensaje_tool in event["tools"]["messages"]:
                    print(f"  [🔧 Traza] Tool ejecutada: devolvió datos internos.")
                    
            # Mostrar la respuesta final o intermedia del agente
            elif "agent" in event:
                mensaje = event["agent"]["messages"][-1]
                # Los mensajes que tienen tool_calls son pensamientos internos, los que tienen content son para el usuario
                if mensaje.tool_calls:
                    nombres_tools = [t['name'] for t in mensaje.tool_calls]
                    print(f"  [🧠 Traza] El agente decide invocar la(s) tool(s): {', '.join(nombres_tools)}")
                elif mensaje.content:
                    print(f"\n🤖 Agente: {mensaje.content}")

if __name__ == "__main__":
    iniciar_chat()