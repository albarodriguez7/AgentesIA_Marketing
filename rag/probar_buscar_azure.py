# Prueba: la búsqueda por significado en Azure encuentra el NIF aunque la ley no diga 'NIF'

from dotenv import load_dotenv

load_dotenv()

from rag.biblioteca_azure import buscar_en_azure

if __name__ == "__main__":
    pregunta = "¿Tengo que poner mi NIF en la web?"
    for trozo, puntuacion in buscar_en_azure(pregunta, k=3):
        print(f"{puntuacion:.3f} · {trozo.metadata['ley']} art. {trozo.metadata['articulo']} · {trozo.page_content[:70]}…")