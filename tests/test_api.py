import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "app"))
from fastapi.testclient import TestClient
import main

class FakeRetriever:
    chunks = [1, 2, 3]
    def search(self, q): return [{"doc": "Matrícula", "ref": "Art. 9", "rrf": 0.1, "text": "texto"}]

def setup_function(_):
    main._retriever = FakeRetriever()

def test_version():
    assert TestClient(main.app).get("/version").json()["version"]

def test_ask_ok(monkeypatch):
    monkeypatch.setattr(main, "build_user_prompt", lambda q, h: "p")
    monkeypatch.setattr(main, "ollama_chat", lambda m, s, u: ("Respuesta (Matrícula, Art. 9)", {"total_s": 1}))
    r = TestClient(main.app).post("/ask", json={"pregunta": "¿Qué pasa si me retiro?"})
    assert r.status_code == 200 and "Art. 9" in r.json()["respuesta"]
    assert r.json()["fuentes"][0]["doc"] == "Matrícula"

def test_config_invalida():
    r = TestClient(main.app).post("/ask", json={"pregunta": "x", "config": "C0"})
    assert r.status_code == 400
