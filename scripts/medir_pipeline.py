"""Mide el pipeline. Requiere `gh` autenticado (lo hace el autor) y el runner en marcha.
Uso:  python scripts/medir_pipeline.py normal 10   |   fallo 3   |   manual 5   |   latencia 10
Escribe resultados/<modo>.json
"""
import json, subprocess, sys, time, statistics as st, pathlib, requests
OUT = pathlib.Path("resultados"); OUT.mkdir(exist_ok=True)
modo = sys.argv[1]; n = int(sys.argv[2])
WF = "ci-cd.yml"
def sh(*a): return subprocess.run(a, capture_output=True, text=True, check=True).stdout
def secs(a, b):
    from datetime import datetime
    f = lambda s: datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")
    return (f(b) - f(a)).total_seconds()

def una_ejecucion(escenario):
    antes = {r["databaseId"] for r in json.loads(sh("gh", "run", "list", "--workflow", WF, "--json", "databaseId", "-L", "5"))}
    sh("gh", "workflow", "run", WF, "-f", f"escenario={escenario}")
    rid = None
    for _ in range(30):
        time.sleep(3)
        for r in json.loads(sh("gh", "run", "list", "--workflow", WF, "--json", "databaseId", "-L", "5")):
            if r["databaseId"] not in antes: rid = r["databaseId"]
        if rid: break
    subprocess.run(["gh", "run", "watch", str(rid), "--exit-status"], capture_output=True)
    j = json.loads(sh("gh", "run", "view", str(rid), "--json", "conclusion,createdAt,updatedAt,jobs"))
    jobs = {x["name"]: {"s": secs(x["startedAt"], x["completedAt"]), "resultado": x["conclusion"]} for x in j["jobs"]}
    return {"run": rid, "conclusion": j["conclusion"], "total_s": secs(j["createdAt"], j["updatedAt"]), "jobs": jobs}

def resumen(xs):
    if not xs: return {}
    return {"n": len(xs), "mediana": round(st.median(xs), 2), "media": round(st.mean(xs), 2),
            "min": round(min(xs), 2), "max": round(max(xs), 2), "desv": round(st.pstdev(xs), 2) if len(xs) > 1 else 0}

if modo in ("normal", "fallo"):
    runs = [una_ejecucion(modo) for _ in range(n)]
    res = {"modo": modo, "ejecuciones": runs,
           "exitosas": sum(r["conclusion"] == "success" for r in runs),
           "total_s": resumen([r["total_s"] for r in runs])}
    for job in ("test", "build", "deploy"):
        res[f"{job}_s"] = resumen([r["jobs"][job]["s"] for r in runs if job in r["jobs"]])
elif modo == "manual":
    # Línea base: construir y desplegar a mano en el servidor (ejecutar en la máquina Linux)
    ts = []
    for _ in range(n):
        t0 = time.time()
        sh("docker", "build", "-t", "asistente-manual:test", "--build-arg", "APP_VERSION=manual", ".")
        sh("bash", "-c", "IMAGE=asistente-manual TAG=test docker compose up -d --no-build")
        for _ in range(60):
            try:
                if requests.get("http://localhost:8000/health", timeout=3).ok: break
            except Exception: pass
            time.sleep(2)
        ts.append(time.time() - t0)
    res = {"modo": "manual", "total_s": resumen(ts), "valores": [round(x, 2) for x in ts]}
elif modo == "latencia":
    preguntas = ["¿Cuántas matrículas se pueden tener por asignatura?", "¿Cuál es el plazo para el retiro voluntario?",
                 "¿Qué opciones de titulación existen?", "¿Qué es una pasantía?", "¿Cómo funciona la gratuidad?"]
    ts, ok = [], 0
    for i in range(n):
        t0 = time.time()
        r = requests.post("http://localhost:8000/ask", json={"pregunta": preguntas[i % 5]}, timeout=600)
        ts.append(time.time() - t0); ok += r.ok
    res = {"modo": "latencia", "correctas_http": ok, "total_s": resumen(ts)}
(OUT / f"{modo}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: v for k, v in res.items() if k != "ejecuciones"}, ensure_ascii=False, indent=1))
