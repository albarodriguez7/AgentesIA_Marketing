"""Prueba mínima: ¿mi portátil puede hablar con los modelos desplegados en Azure?"""
import os

from dotenv import load_dotenv

load_dotenv()

from langchain.chat_models import init_chat_model
from langchain_openai import OpenAIEmbeddings

URL_AZURE = os.environ["AZURE_OPENAI_ENDPOINT"].rstrip("/") + "/openai/v1/"
CLAVE_AZURE = os.environ["AZURE_OPENAI_API_KEY"]

if __name__ == "__main__":
    # 1. El modelo de texto
    modelo = init_chat_model("openai:gpt-4.1-mini", base_url=URL_AZURE, api_key=CLAVE_AZURE)
    respuesta = modelo.invoke("Responde solo con esta frase: Hola desde Azure en Suecia.")
    print("Texto:", respuesta.content)

    # 2. El modelo de embeddings
    embeddings = OpenAIEmbeddings(model="text-embedding-3-small", base_url=URL_AZURE, api_key=CLAVE_AZURE)
    vector = embeddings.embed_query("aviso legal")
    print("Embedding: lista de", len(vector), "números")