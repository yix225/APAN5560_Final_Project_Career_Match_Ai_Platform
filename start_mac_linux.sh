#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
echo "CareerMatch AI: starting Docker. Open http://localhost:8000 when ready."
exec docker compose up --build
