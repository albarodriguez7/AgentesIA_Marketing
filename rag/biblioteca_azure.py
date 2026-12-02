# La biblioteca de leyes en Azure AI Search: crear el índice, llenarlo y buscar


import os

from azure.core.credentials import AzureKeyCredential
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import (
    HnswAlgorithmConfiguration,
    HnswParameters,
    SearchableField,
    SearchField,
    SearchFieldDataType,
    SearchIndex,
    SimpleField,
    VectorSearch,
    VectorSearchAlgorithmMetric,
    VectorSearchProfile,
)

from azure.search.documents import SearchClient

from compartido.modelos import crear_embeddings
from rag.cargar_documentos import cargar_documentos, trocear_documentos
from azure.search.documents.models import VectorizedQuery
from langchain_core.documents import Document



NOMBRE_INDICE = "textos-legales"
DIMENSIONES = 1536  # el tamaño de los embeddings de text-embedding-3-small


def llave_azure_search() -> AzureKeyCredential:
    # La llave de la biblioteca, leída del .env
    return AzureKeyCredential(os.environ["AZURE_SEARCH_KEY"])


def crear_indice():
    # Crea (o actualiza) la estantería con el formato de ficha de cada trozo de ley
    campos = [
        SimpleField(name="id", type=SearchFieldDataType.String, key=True), # Solo el ID tiene una key diferente para cada uno
        SearchableField(name="contenido", type=SearchFieldDataType.String),
        SearchField(
            name="vector",
            type=SearchFieldDataType.Collection(SearchFieldDataType.Single),  # Collection(SearchFieldDataType.Single) --> Una lista de números decimales
            searchable=True,
            vector_search_dimensions=DIMENSIONES,
            vector_search_profile_name="perfil-vectores",
        ),
        SimpleField(name="ley", type=SearchFieldDataType.String, filterable=True),
        SimpleField(name="articulo", type=SearchFieldDataType.String, filterable=True),
        SimpleField(name="tema", type=SearchFieldDataType.String, filterable=True),
        SimpleField(name="url", type=SearchFieldDataType.String),
    ]

    busqueda_por_significado = VectorSearch(
        algorithms=[
            HnswAlgorithmConfiguration(
                name="hnsw-coseno",
                parameters=HnswParameters(metric=VectorSearchAlgorithmMetric.COSINE),  # HNSW es el sistema para buscar rápido entre muchos vectores, y COSINE dice que el parecido se mide por coseno
            )
        ],
        profiles=[VectorSearchProfile(name="perfil-vectores", algorithm_configuration_name="hnsw-coseno")],
    )


    indice = SearchIndex(name=NOMBRE_INDICE, fields=campos, vector_search=busqueda_por_significado)
    cliente = SearchIndexClient(endpoint=os.environ["AZURE_SEARCH_ENDPOINT"], credential=llave_azure_search())
    cliente.create_or_update_index(indice)





def cliente_busqueda() -> SearchClient:
    # Mete fichas en la estantería y busca en ella
    return SearchClient(
        endpoint=os.environ["AZURE_SEARCH_ENDPOINT"],
        index_name=NOMBRE_INDICE,
        credential=llave_azure_search(),
    )


def llenar_indice() -> int:
    # Trocea los artículos, calcula sus embeddings y los sube como fichas. Devuelve cuántas subió
    trozos = trocear_documentos(cargar_documentos())
    textos = [trozo.page_content for trozo in trozos]
    vectores = crear_embeddings().embed_documents(textos)

    fichas = []
    for numero, (trozo, vector) in enumerate(zip(trozos, vectores)):
        fichas.append({
            "id": f"trozo-{numero}",
            "contenido": trozo.page_content,
            "vector": vector,
            "ley": trozo.metadata["ley"],
            "articulo": trozo.metadata["articulo"],
            "tema": trozo.metadata["tema"],
            "url": trozo.metadata["url"],
        })

    cliente_busqueda().upload_documents(fichas)
    return len(fichas)



def buscar_en_azure(pregunta: str, k: int = 3, filtro: dict | None = None) -> list:
    # Busca por significado en Azure. Devuelve [(trozo, puntuacion)], igual que Chroma


    # 1. La pregunta, convertida en números
    vector = crear_embeddings().embed_query(pregunta)
    consulta = VectorizedQuery(vector=vector, k_nearest_neighbors=k, fields="vector")

    # 2. El filtro, traducido al idioma de Azure: {"tema": "aviso legal"} → "tema eq 'aviso legal'"
    filtro_azure = None
    if filtro is not None:
        filtro_azure = " and ".join(f"{campo} eq '{valor}'" for campo, valor in filtro.items())

    # 3. El bibliotecario busca las k fichas más parecidas
    resultados = cliente_busqueda().search(
        search_text=None,
        vector_queries=[consulta],
        filter=filtro_azure,
        top=k,
        select=["contenido", "ley", "articulo", "tema", "url"],
    )

    # 4. Cada ficha, convertida al mismo formato que devolvía Chroma
    encontrados = []
    for ficha in resultados:
        trozo = Document(
            page_content=ficha["contenido"],
            metadata={"ley": ficha["ley"], "articulo": ficha["articulo"], "tema": ficha["tema"], "url": ficha["url"]},
        )
        encontrados.append((trozo, ficha["@search.score"]))
    return encontrados




if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv()
    crear_indice()
    print(f"Índice '{NOMBRE_INDICE}' listo en Azure AI Search")
    total = llenar_indice()
    print(f"Subidas {total} fichas")