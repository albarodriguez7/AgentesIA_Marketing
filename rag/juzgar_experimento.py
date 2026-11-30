# Pasa el juez de fidelidad a un experimento ya hecho, sin volver a ejecutar el agente
from dotenv import load_dotenv

load_dotenv()

from langsmith import evaluate

from rag.experimento_redactor import fiel_a_la_ley

EXPERIMENTO = "redactor-citas-5dc40502"

if __name__ == "__main__":
    evaluate(EXPERIMENTO, evaluators=[fiel_a_la_ley])