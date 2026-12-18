import json, re, time, unicodedata, subprocess, threading
import numpy as np, requests
from config import *

# ---------- texto ----------
STOP = set("de la el en y a los las del que se por con para un una al lo como su sus es o".split())
def norm(s):
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))
def tokens(s):
    return [t for t in re.findall(r"[a-z0-9]+", norm(s)) if t not in STOP]

# ---------- Ollama ----------
def embed(texts, batch=16):
    out = []
    for i in range(0, len(texts), batch):
        r = requests.post(f"{OLLAMA_URL}/api/embed",
                          json={"model": EMBED_MODEL, "input": texts[i:i+batch], "keep_alive": KEEP_ALIVE},
                          timeout=600)
        r.raise_for_status()
        out += r.json()["embeddings"]
    a = np.array(out, dtype="float32")
    return a / (np.linalg.norm(a, axis=1, keepdims=True) + 1e-9)

def ollama_chat(model, system, user):
    body = {"model": model, "stream": False, "think": False, "keep_alive": KEEP_ALIVE,
            "options": GEN_OPTIONS,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    t0 = time.time()
    r = requests.post(f"{OLLAMA_URL}/api/chat", json=body, timeout=1800)
    r.raise_for_status()
    j = r.json()
    ns = 1e9
    return j["message"]["content"], {
        "wall_s": round(time.time() - t0, 3),
        "total_s": round(j.get("total_duration", 0) / ns, 3),
        "load_s": round(j.get("load_duration", 0) / ns, 3),
        "prompt_tokens": j.get("prompt_eval_count"),
        "prompt_eval_s": round(j.get("prompt_eval_duration", 0) / ns, 3),
        "gen_tokens": j.get("eval_count"),
        "gen_s": round(j.get("eval_duration", 0) / ns, 3),
        "tokens_per_s": round(j["eval_count"] / (j["eval_duration"] / ns), 2) if j.get("eval_duration") else None,
    }

def ollama_ps(model):
    """Cuánto del modelo está en VRAM (informa si hay descarga parcial a RAM)."""
    try:
        for m in requests.get(f"{OLLAMA_URL}/api/ps", timeout=10).json().get("models", []):
            if m["name"].startswith(model.split(":")[0]) and model in (m["name"], m.get("model")):
                return {"model_bytes": m.get("size"), "vram_bytes": m.get("size_vram")}
    except Exception:
        pass
    return {}

def openai_chat(cfg, system, user):
    import os
    key = os.environ[cfg["key_env"]]
    body = {"model": cfg["model"], "temperature": 0, "seed": 42,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    t0 = time.time()
    r = requests.post(cfg["base_url"].rstrip("/") + "/chat/completions", json=body,
                      headers={"Authorization": f"Bearer {key}"}, timeout=300)
    r.raise_for_status()
    j = r.json()
    u = j.get("usage", {})
    return j["choices"][0]["message"]["content"], {
        "wall_s": round(time.time() - t0, 3), "prompt_tokens": u.get("prompt_tokens"),
        "gen_tokens": u.get("completion_tokens")}

# ---------- VRAM ----------
class VramPeak:
    """Mide el pico de VRAM usada (MiB) con nvidia-smi mientras se genera."""
    def __enter__(self):
        self.peak, self._run = 0, True
        def loop():
            while self._run:
                try:
                    v = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                                       capture_output=True, text=True, timeout=5).stdout.strip().split("\n")[0]
                    self.peak = max(self.peak, int(v))
                except Exception:
                    pass
                time.sleep(0.25)
        self.t = threading.Thread(target=loop, daemon=True); self.t.start(); return self
    def __exit__(self, *a):
        self._run = False; self.t.join(timeout=2)

# ---------- índice y recuperación ----------
def load_index():
    chunks = [json.loads(l) for l in (INDEX_DIR / "chunks.jsonl").read_text(encoding="utf-8").splitlines()]
    vecs = np.load(INDEX_DIR / "vectors.npy")
    return chunks, vecs

class Retriever:
    def __init__(self):
        from rank_bm25 import BM25Okapi
        self.chunks, self.vecs = load_index()
        self.bm25 = BM25Okapi([tokens(c["doc"] + " " + c["text"]) for c in self.chunks])

    def search(self, query, k_cand=TOP_CANDIDATES, k_ctx=TOP_CONTEXT):
        qv = embed([query])[0]
        dense = np.argsort(-(self.vecs @ qv))[:k_cand]
        sparse = np.argsort(-self.bm25.get_scores(tokens(query)))[:k_cand]
        score = {}
        for ranking in (dense, sparse):
            for r, i in enumerate(ranking):
                score[int(i)] = score.get(int(i), 0) + 1 / (RRF_K + r + 1)
        top = sorted(score, key=score.get, reverse=True)[:k_cand]
        # Aquí puede insertarse el reordenador (cross-encoder); por defecto se usa el orden RRF.
        return [{**self.chunks[i], "rrf": round(score[i], 5)} for i in top[:k_ctx]]

def build_context(hits):
    return "\n\n".join(f"[{h['doc']} — {h['ref']}]\n{h['text']}" for h in hits)

def build_user_prompt(question, hits=None):
    if hits is None:
        return question
    return f"CONTEXTO:\n{build_context(hits)}\n\nPREGUNTA: {question}"
