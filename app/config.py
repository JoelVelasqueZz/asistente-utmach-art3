"""Configuración central del estudio. Cambia aquí, no en los demás scripts."""
from pathlib import Path

BASE = Path(__file__).parent
CORPUS_DIR = BASE / "corpus"          # PDFs públicos (CES, LOES, UTMACH)
INDEX_DIR = BASE / "index"            # fragmentos + vectores
RESULTS_DIR = BASE / "results"        # salidas crudas (JSONL)
QUESTIONS_FILE = BASE / "questions.csv"

import os
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
EMBED_MODEL = "bge-m3"

# Parámetros de generación (fijos para reproducibilidad)
GEN_OPTIONS = {"temperature": 0, "seed": 42, "num_ctx": 8192}
KEEP_ALIVE = "10m"

# Recuperación
TOP_CANDIDATES = 20   # candidatos tras fusionar BM25 + densa
TOP_CONTEXT = 5       # fragmentos que pasan al modelo
RRF_K = 60
MAX_WORDS_CHUNK = 600  # un artículo más largo se divide
OVERLAP_WORDS = 80

# Configuraciones experimentales
# kind: "ollama" (local) u "openai" (API compatible, línea base comercial)
CONFIGS = {
    "C0": {"kind": "ollama", "model": "qwen3.5:4b", "rag": False},
    "C1": {"kind": "ollama", "model": "qwen3.5:4b", "rag": True},
    "C2": {"kind": "ollama", "model": "qwen3.5:9b", "rag": True},
    # C3 se activa cuando decidas el modelo comercial (ver README):
    # "C3": {"kind": "openai", "model": "NOMBRE_EXACTO", "rag": True,
    #        "base_url": "https://api.openai.com/v1", "key_env": "COMMERCIAL_API_KEY"},
}

ABSTENTION = ("No encuentro esta información en la normativa disponible; "
              "consulte a la Secretaría Académica.")

SYSTEM_RAG = (
    "Eres un asistente que responde preguntas de estudiantes sobre la normativa de "
    "educación superior de Ecuador. Responde en español, solo con la información del "
    "CONTEXTO. Cita siempre el documento y el artículo entre paréntesis, por ejemplo "
    "(Reglamento de Régimen Académico, Art. 75). Si el contexto no contiene la respuesta, "
    f"responde exactamente: \"{ABSTENTION}\" No inventes artículos ni datos."
)
SYSTEM_NORAG = (
    "Eres un asistente que responde preguntas de estudiantes sobre la normativa de "
    "educación superior de Ecuador. Responde en español de forma breve y precisa, "
    "citando el artículo si lo conoces. Si no sabes la respuesta, dilo."
)
