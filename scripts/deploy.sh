#!/usr/bin/env bash
# Despliegue con comprobación de salud y retroceso automático.
# Uso: IMAGE=ghcr.io/joelvelasquezz/asistente-utmach TAG=<sha> ./scripts/deploy.sh
set -uo pipefail
cd "$(dirname "$0")/.."
: "${IMAGE:?falta IMAGE}"; : "${TAG:?falta TAG}"
# Fuera de la carpeta del runner: actions/checkout borra los archivos no versionados.
DIR="$HOME/.asistente"; mkdir -p "$DIR"
LOG=${DEPLOY_LOG:-$DIR/deploy_log.jsonl}
STATE="$DIR/.estado_despliegue"; PREV=""; [ -f "$STATE" ] && PREV=$(cat "$STATE")
now() { date +%s.%N; }
T0=$(now)
export IMAGE TAG
ok=0
if docker compose pull app && docker compose up -d --remove-orphans; then
for i in $(seq 1 60); do
  if curl -fsS http://localhost:8000/health >/dev/null 2>&1; then ok=1; break; fi
  sleep 2
done
fi
T1=$(now)
if [ "$ok" = 1 ]; then
  echo "$TAG" > "$STATE"
  printf '{"evento":"deploy","tag":"%s","previo":"%s","resultado":"ok","segundos":%.2f}\n' "$TAG" "$PREV" "$(echo "$T1 - $T0" | bc)" >> "$LOG"
  echo "Despliegue OK ($TAG)"; exit 0
fi
echo "Falló la comprobación de salud de $TAG"
if [ -n "$PREV" ]; then
  FALLIDA="$TAG"; export TAG="$PREV"; docker compose up -d
  for i in $(seq 1 60); do curl -fsS http://localhost:8000/health >/dev/null 2>&1 && break; sleep 2; done
  T2=$(now)
  printf '{"evento":"rollback","tag":"%s","revertido_a":"%s","resultado":"revertido","segundos_hasta_fallo":%.2f,"segundos_rollback":%.2f}\n' "$FALLIDA" "$PREV" "$(echo "$T1 - $T0" | bc)" "$(echo "$T2 - $T1" | bc)" >> "$LOG"
  echo "Revertido a $PREV"
else
  printf '{"evento":"deploy","tag":"%s","resultado":"fallo_sin_previo"}\n' "$TAG" >> "$LOG"
fi
exit 1
