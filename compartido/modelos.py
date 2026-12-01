# Centralita: crea los modelos de IA en OpenAI o en Azure, según PROVEEDOR_IA del .env


import os

from langchain.chat_models import init_chat_model
from langchain_openai import OpenAIEmbeddings


def usar_azure() -> bool:
    # True si en el .env pone PROVEEDOR_IA=azure
    return os.getenv("PROVEEDOR_IA", "openai") == "azure"


def url_azure() -> str:
    # La dirección de tu oficina de Azure, con la puerta compatible con OpenAI
    return os.environ["AZURE_OPENAI_ENDPOINT"].rstrip("/") + "/openai/v1/"


def crear_modelo(nombre: str = "gpt-4.1-mini", temperatura: float = 0):
    # El cerebro que escribe, en OpenAI o en Azure
    if usar_azure():
        return init_chat_model(
            f"openai:{nombre}",
            temperature=temperatura,
            base_url=url_azure(),
            api_key=os.environ["AZURE_OPENAI_API_KEY"],
        )
    return init_chat_model(f"openai:{nombre}", temperature=temperatura)


def crear_embeddings():
    # El cerebro de los embeddings, en OpenAI o en Azure
    if usar_azure():
        return OpenAIEmbeddings(
            model="text-embedding-3-small",
            base_url=url_azure(),
            api_key=os.environ["AZURE_OPENAI_API_KEY"],
        )
    return OpenAIEmbeddings(model="text-embedding-3-small")