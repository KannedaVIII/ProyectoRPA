import os
import json
from langchain_community.vectorstores import Chroma
from langchain_openai import OpenAIEmbeddings
from langchain_core.documents import Document

def index_workflows(procedures_dir="procedures", persist_directory="chroma_db"):
    documents = []
    
    # 1. Leer todos los archivos JSON en la carpeta procedures/
    if not os.path.exists(procedures_dir):
        print(f"Error: No existe la carpeta {procedures_dir}")
        return

    for filename in os.listdir(procedures_dir):
        if filename.endswith(".json"):
            filepath = os.path.join(procedures_dir, filename)
            with open(filepath, 'r', encoding='utf-8') as f:
                workflow = json.load(f)
                
                # 2. Crear el contenido "buscable" para el agente
                # Usamos el título, descripción y tags para que el agente entienda para qué sirve
                content = f"Título: {workflow['titulo']}\nDescripción: {workflow['descripcion']}\nTags: {', '.join(workflow['tags'])}"
                
                # 3. Guardar el JSON original en los metadatos para poder recuperarlo entero después
                metadata = {
                    "id": workflow["id"],
                    "workflow_json": json.dumps(workflow) # Guardamos el JSON como string
                }
                
                doc = Document(page_content=content, metadata=metadata)
                documents.append(doc)

    if not documents:
        print("No se encontraron workflows para indexar.")
        return

    # 4. Configurar el motor de Embeddings apuntando a LM Studio (como pide la práctica)
    embeddings = OpenAIEmbeddings(
        openai_api_base="http://localhost:1234/v1",
        openai_api_key="lm-studio",
        check_embedding_ctx_length=False
    )

    # 5. Crear la base de datos ChromaDB y hacerla persistente en disco
    print(f"Indexando {len(documents)} procedimientos en ChromaDB...")
    vectorstore = Chroma.from_documents(
        documents=documents, 
        embedding=embeddings, 
        persist_directory=persist_directory
    )
    print(f"¡Indexación completada! Base de datos guardada en: {persist_directory}")


if __name__ == "__main__":
    index_workflows()