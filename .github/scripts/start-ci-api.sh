#!/usr/bin/env bash
# Démarre une instance isolée et attend que l'API soit disponible.
set -euo pipefail

job_name=$1
python -m alembic -c backend/alembic.ini upgrade head
(cd backend && exec python -m uvicorn app.main:app --port 8000) > "$EVALUATION_DIR/$job_name-api.log" 2>&1 &
curl --retry 20 --retry-delay 1 --retry-connrefused --fail http://127.0.0.1:8000/ready
