#!/usr/bin/env bash
# Parcours Playwright sur le poste (revue de nuit, décision du porteur du 14/12/2026 : la CI GitHub plus tard) :
#   bash frontend/e2e/lancer-parcours.sh
# Compile le site, démarre l'API locale (port 8000) seulement si elle ne répond pas, démarre le site compilé sur
# 127.0.0.1:3001, joue parcours.spec.ts et jalon4.spec.ts (ordinateur et téléphone), puis arrête les seuls
# processus qu'il a démarrés. Jamais contre le site en ligne (playwright.config.ts refuse toute adresse distante).
# Code de retour : celui de Playwright. Rapport des échecs : frontend/test-results/ (captures, contexte).
set -euo pipefail
cd "$(dirname "$0")/.."
FRONT=$PWD
BACK=$FRONT/../backend
JOURNAL=$(mktemp -d)
PIDS=()
arreter() { for p in "${PIDS[@]}"; do kill "$p" 2>/dev/null || true; done; rm -rf "${JOURNAL:?}"; }
trap arreter EXIT

attendre() {  # adresse : jusqu'à 60 s
  for _ in $(seq 60); do curl -s -o /dev/null -m 5 "$1" && return 0; sleep 1; done
  echo "Pas de réponse de $1" >&2; return 1
}

if ! curl -s -o /dev/null -m 5 http://127.0.0.1:8000/api/sante; then
  (cd "$BACK" && exec .venv/bin/python manage.py runserver 127.0.0.1:8000 --noreload > "$JOURNAL/api.log" 2>&1) &
  PIDS+=($!)
  attendre http://127.0.0.1:8000/api/sante
  echo "API locale démarrée pour les parcours"
fi
if curl -s -o /dev/null -m 5 http://127.0.0.1:3001/; then
  echo "Le port 3001 est déjà pris : arrêter ce serveur, puis relancer." >&2; exit 1
fi
npm run build > "$JOURNAL/build.log" 2>&1 || { tail -30 "$JOURNAL/build.log" >&2; exit 1; }
PORT=3001 HOST=127.0.0.1 node .output/server/index.mjs > "$JOURNAL/site.log" 2>&1 &
PIDS+=($!)
attendre http://127.0.0.1:3001/
E2E_URL=http://127.0.0.1:3001 npx playwright test e2e/parcours.spec.ts e2e/jalon4.spec.ts
