#!/usr/bin/env bash
# İlk çalıştırmada kurulumu yapar, sonra uygulamayı başlatır. Durdurmak için Ctrl+C.
set -euo pipefail
cd "$(dirname "$0")"
command -v node >/dev/null || { echo "Node.js 20.9 veya üstü gerekli: https://nodejs.org"; exit 1; }
if [ ! -x backend/.venv/bin/python ]; then
  command -v python3.12 >/dev/null || { echo "Python 3.12 gerekli: https://www.python.org/downloads/"; exit 1; }
  python3.12 -m venv backend/.venv
fi
[ -f .env ] || cp .env.example .env
if [ ! -f backend/.venv/.kuruldu ] || [ backend/requirements.txt -nt backend/.venv/.kuruldu ]; then
  backend/.venv/bin/python -m pip install -q -r backend/requirements.txt
  [ -n "${CHROMIUM_YOLU:-}" ] || backend/.venv/bin/python -m playwright install chromium
  touch backend/.venv/.kuruldu
fi
(cd frontend && { [ node_modules -nt package-lock.json ] || { npm ci && touch node_modules; }; npm run build; })
backend/.venv/bin/python -m uvicorn borsapusula.api.ana:app --app-dir backend --port 8000 &
ARKA=$!
trap 'kill $ARKA 2>/dev/null' EXIT
echo "BorsaPusula hazır: http://127.0.0.1:3000"
cd frontend && npm run start
