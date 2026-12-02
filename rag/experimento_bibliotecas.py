# Mismo examen a las dos bibliotecas: Chroma (portátil) y Azure AI Search (nube)

from dotenv import load_dotenv

load_dotenv()

from langsmith import evaluate

from rag.base_vectorial import abrir_base
from rag.biblioteca_azure import buscar_en_azure
from rag.evaluar_buscador import etiqueta
from rag.experimento_trozos import hit_1, hit_3
from rag.subir_dataset import NOMBRE_DATASET


def buscador_chroma(inputs: dict) -> dict:
    resultados = abrir_base().similarity_search_with_relevance_scores(inputs["pregunta"], k=3)
    return {"articulos": [etiqueta(trozo) for trozo, puntuacion in resultados]}


def buscador_azure(inputs: dict) -> dict:
    resultados = buscar_en_azure(inputs["pregunta"], k=3)
    return {"articulos": [etiqueta(trozo) for trozo, puntuacion in resultados]}


if __name__ == "__main__":
    for nombre, buscador in [("chroma", buscador_chroma), ("azure", buscador_azure)]:
        evaluate(
            buscador,
            data=NOMBRE_DATASET,
            evaluators=[hit_1, hit_3],
            experiment_prefix=f"biblioteca-{nombre}",
            metadata={"biblioteca": nombre, "tamaño": 500, "k": 3},
        )