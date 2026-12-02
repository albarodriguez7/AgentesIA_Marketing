"""La ventanilla del agente: recibe la URL de una web y devuelve su auditoría."""
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel

from auditoria.agente_auditoria import agente
from auditoria.informe import NOMBRES_COMPROBACIONES, NOMBRES_CRITERIOS, mejoras_ordenadas, nombre_legible

CARPETA_WEB = Path(__file__).parent

app = FastAPI(title="Auditoría de captación")


class Peticion(BaseModel):
    url: str


def comprobaciones_para_web(comprobaciones: dict) -> list[dict]:
    """{'whatsapp': False, ...} → [{'nombre': 'Enlace a WhatsApp', 'valor': 'no'}, ...]"""
    tarjetas = []
    for clave, cumple in comprobaciones.items():
        valor = "si" if cumple else "no"
        tarjetas.append({"nombre": NOMBRES_COMPROBACIONES.get(clave, clave), "valor": valor})
    return tarjetas


def primera_impresion_para_web(valoracion) -> list[dict]:
    tarjetas = []
    for clave, criterio in valoracion:
        tarjetas.append({
            "nombre": NOMBRES_CRITERIOS.get(clave, clave),
            "valor": criterio.cumple,
            "prueba": criterio.prueba,
        })
    return tarjetas


def fuentes_para_web(fuentes: list) -> list[dict]:
    """Una entrada por artículo (aunque haya 2 trozos del mismo)."""
    vistas = {}
    for fuente in fuentes:
        etiqueta = f"{fuente['ley']} art. {fuente['articulo']}"
        vistas[etiqueta] = fuente["url"]
    return [{"etiqueta": etiqueta, "url": url} for etiqueta, url in vistas.items()]


@app.get("/")
def inicio():
    """La página web."""
    return FileResponse(CARPETA_WEB / "index.html")


@app.post("/auditar")
def auditar(peticion: Peticion) -> dict:
    resultado = agente.invoke({"url": peticion.url})

    if resultado["html"] is None:
        return {"ok": False, "error": "No se pudo descargar la web"}

    return {
        "ok": True,
        "url": peticion.url,
        "conversion": comprobaciones_para_web(resultado["conversion"]),
        "confianza": comprobaciones_para_web(resultado["confianza"]),
        "primera_impresion": primera_impresion_para_web(resultado["primera_impresion"]),
        "mejoras": [nombre_legible(clave) for clave in mejoras_ordenadas(resultado)][:3],
        "fuentes": fuentes_para_web(resultado["fuentes_legales"] or []),
        "informe": resultado["informe"],
    }
