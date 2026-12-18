# Asistente normativo UTMACH: despliegue con Docker y GitHub Actions

API que responde preguntas de estudiantes sobre normativa de educación superior de Ecuador (CES y UTMACH) con recuperación aumentada (BM25 + búsqueda densa) y un modelo local servido por Ollama. El repositorio contiene la aplicación, su imagen de contenedor y un pipeline CI/CD con retroceso automático ante un despliegue fallido.

**Artículo:** pendiente de publicación (el enlace se añadirá aquí).

Es un prototipo de investigación, no un servicio oficial de la universidad. Las respuestas pueden tener errores: verifique siempre la norma citada.

## Sobre las mediciones

Las mediciones se hicieron en un repositorio privado, sobre el commit `39d6b4e`. El código de esa versión es el mismo que el de este repositorio, salvo `README.md` y `LICENSE`. Este repositorio es una copia con un historial nuevo, por lo que ese identificador de commit no existe aquí.

## Requisitos

- Linux (probado en Ubuntu 24.04 sobre WSL2) con Docker Engine y Docker Compose v2.
- Opcional: GPU NVIDIA con NVIDIA Container Toolkit (probado con 6 GB de VRAM).
- Espacio para la imagen de Ollama (unos 8,6 GB en disco) y los modelos `bge-m3` y `qwen3.5:4b` (unos 4,5 GB).

## Cómo ejecutarlo en local

```bash
# 1. Construir la imagen de la aplicación
docker build -t asistente-utmach:local .

# 2. Indicar qué imagen usa Compose
export IMAGE=asistente-utmach TAG=local
# Solo con GPU:
export COMPOSE_FILE=docker-compose.yml:docker-compose.gpu.yml

# 3. Descargar los modelos (solo la primera vez)
./scripts/preparar_modelos.sh

# 4. Levantar el servicio
docker compose up -d
curl http://localhost:8000/health
curl -X POST http://localhost:8000/ask -H 'Content-Type: application/json' \
  -d '{"pregunta": "¿Qué es una pasantía?"}'
```

`/ask` usa la configuración `C1` (`qwen3.5:4b` con recuperación). `C2` requiere además `qwen3.5:9b`, que el script no descarga.

## Pruebas

```bash
pip install -r requirements-dev.txt
pytest -q
```

Las pruebas simulan la recuperación y el modelo; no necesitan Ollama.

## Pipeline

`.github/workflows/ci-cd.yml` se ejecuta con cada `push` a `main` o a mano:

1. `test`: pruebas en un ejecutor de GitHub.
2. `build`: construye la imagen y la publica en GHCR.
3. `deploy`: en un ejecutor propio con la etiqueta `servidor-utmach`, ejecuta `scripts/deploy.sh`, que comprueba `/health` y vuelve a la versión anterior si falla. El estado y el registro se guardan en `~/.asistente/`.

Para usarlo en otra cuenta, cambie `IMAGE` en el workflow (en minúsculas) y registre su propio ejecutor. No conecte un ejecutor propio a un repositorio público sin revisar los riesgos que describe GitHub.

El escenario `fallo` (ejecución manual) intenta desplegar una etiqueta inexistente para probar el retroceso. `scripts/medir_pipeline.py` mide tiempos del pipeline, del despliegue manual y de `/ask`; requiere `gh` autenticado según el modo.

## Estructura

| Ruta | Contenido |
|---|---|
| `app/` | API FastAPI (`main.py`), recuperación y llamadas a Ollama (`common.py`), configuración (`config.py`) |
| `index/` | Fragmentos y vectores ya construidos de la normativa (677 fragmentos) |
| `scripts/` | Despliegue, descarga de modelos y medición |
| `tests/` | Pruebas de la API |
| `Dockerfile`, `docker-compose*.yml` | Imagen y servicios (`app` y `ollama`; el segundo archivo activa la GPU) |
| `.github/workflows/` | Pipeline CI/CD |

## Licencia

El código se distribuye bajo licencia MIT (ver `LICENSE`). La licencia **no** cubre el contenido de `index/`, derivado de reglamentos del CES y de la UTMACH, que pertenece a sus emisores.
