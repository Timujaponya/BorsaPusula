#!/usr/bin/env bash
# Docker imajının başlangıcı. Dışarıya yalnız web sunucusu açılır; ikisinden biri kapanırsa kapsayıcı da kapanır ve yeniden başlatılır.
set -uo pipefail
python -m uvicorn borsapusula.api.ana:app --app-dir backend --host 127.0.0.1 --port 8000 &
(cd web && HOSTNAME="${DINLE:-::}" PORT="${PORT:-3000}" exec node server.js) &
trap 'kill $(jobs -p) 2>/dev/null' TERM INT
wait -n
kod=$?
kill $(jobs -p) 2>/dev/null
wait
exit "$kod"
