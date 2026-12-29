#!/usr/bin/env bash
# Démarre ou met à jour la démonstration depuis le dossier du projet.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."

if [[ ! -e .env ]]; then
    umask 077
    jwt_secret=$(openssl rand -hex 32)
    admin_password=$(openssl rand -hex 16)
    postgres_password=$(openssl rand -hex 24)
    (
        set -o noclobber
        cat > .env <<EOF
JWT_SECRET=$jwt_secret
ADMIN_USERNAME=admin
ADMIN_PASSWORD=$admin_password
POSTGRES_PASSWORD=$postgres_password
EOF
    )
fi

# Les ports correspondent au tunnel décrit dans la procédure Azure.
export API_PORT=8000 WEB_PORT=5173
compose=(docker compose -f compose.yaml -f deploy/azure/compose.yaml)
"${compose[@]}" up -d --wait ollama
"${compose[@]}" exec -T ollama sh -ec 'ollama pull "$LLM_MODEL" && ollama pull "$EMBEDDING_MODEL"'
"${compose[@]}" up -d --build --wait --wait-timeout 240
curl --fail --silent --show-error http://127.0.0.1:8000/ready
printf '\n'
curl --fail --silent --show-error --output /dev/null http://127.0.0.1:5173/
"${compose[@]}" ps
