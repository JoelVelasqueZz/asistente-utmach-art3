#!/usr/bin/env bash
# Primera vez en el servidor: descarga los modelos dentro del volumen de Ollama.
set -e
# Valores provisionales: docker-compose.yml exige IMAGE y TAG aunque aquí solo se levante ollama.
export IMAGE="${IMAGE:-ghcr.io/joelvelasquezz/asistente-utmach}" TAG="${TAG:-provisional}"
docker compose up -d ollama
docker compose exec ollama ollama pull bge-m3
docker compose exec ollama ollama pull qwen3.5:4b
