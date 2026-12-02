# La ventanilla del agente: recibe la URL de una web y devuelve su auditoría

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI
from pydantic import BaseModel

from auditoria.agente_auditoria import agente
from auditoria.informe import formatear_resultados

app = FastAPI(title="Auditoría de captación")


class Peticion(BaseModel):
    url: str


@app.post("/auditar")
def auditar(peticion: Peticion) -> dict:
    resultado = agente.invoke({"url": peticion.url})

    if resultado["html"] is None:
        return {"ok": False, "error": "No se pudo descargar la web"}

    return {
        "ok": True,
        "url": peticion.url,
        "resultados": formatear_resultados(resultado),
        "informe": resultado["informe"],
    }