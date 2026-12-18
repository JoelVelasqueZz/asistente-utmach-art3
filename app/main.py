"""API mínima del asistente (Art. 2) para desplegarlo en un contenedor."""
import os, time
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import requests
from config import CONFIGS, SYSTEM_RAG, OLLAMA_URL
from common import Retriever, build_user_prompt, ollama_chat

VERSION = os.environ.get("APP_VERSION", "dev")
app = FastAPI(title="Asistente normativo UTMACH", version=VERSION)
_retriever = None

def retriever():
    global _retriever
    if _retriever is None:
        _retriever = Retriever()
    return _retriever

class Pregunta(BaseModel):
    pregunta: str
    config: str = "C1"

@app.get("/health")
def health():
    """Listo solo si el índice carga y Ollama responde con los modelos."""
    try:
        n = len(retriever().chunks)
    except Exception as e:
        raise HTTPException(503, f"índice no disponible: {e}")
    try:
        tags = requests.get(f"{OLLAMA_URL}/api/tags", timeout=5).json()
        modelos = [m["name"] for m in tags.get("models", [])]
    except Exception as e:
        raise HTTPException(503, f"ollama no responde: {e}")
    return {"estado": "ok", "version": VERSION, "fragmentos": n, "modelos": modelos}

@app.get("/version")
def version():
    return {"version": VERSION}

@app.post("/ask")
def ask(p: Pregunta):
    cfg = CONFIGS.get(p.config)
    if cfg is None or not cfg["rag"]:
        raise HTTPException(400, "config no válida (use C1 o C2)")
    t0 = time.time()
    hits = retriever().search(p.pregunta)
    resp, m = ollama_chat(cfg["model"], SYSTEM_RAG, build_user_prompt(p.pregunta, hits))
    return {"respuesta": resp, "fuentes": [{"doc": h["doc"], "ref": h["ref"]} for h in hits],
            "tiempo_s": round(time.time() - t0, 3), "metricas": m, "version": VERSION}
