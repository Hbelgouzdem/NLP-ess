#!/usr/bin/env bash
# Initialise un SonarQube isolé sur le runner et crée son jeton d'analyse.
set -euo pipefail

sudo sysctl -w vm.max_map_count=524288
docker run --detach --rm --name docuflow-sonar \
  -p 127.0.0.1:9000:9000 \
  -e SONAR_ES_BOOTSTRAP_CHECKS_DISABLE=true \
  -e SONAR_UPDATECENTER_ACTIVATE=false \
  -e SONAR_TELEMETRY_ENABLE=false \
  sonarqube:community

for attempt in {1..90}; do
  if curl --silent --fail --max-time 3 "$SONAR_HOST_URL/api/system/status" | jq -e '.status == "UP"' >/dev/null; then
    break
  fi
  if [ "$attempt" -eq 90 ]; then
    docker logs --tail 100 docuflow-sonar
    exit 1
  fi
  sleep 2
done

# Le mot de passe doit combiner majuscule, minuscule, chiffre et caractère spécial.
password="Aa1!$(openssl rand -hex 32)"
echo "::add-mask::$password"
echo 'Initialiser le mot de passe administrateur.'
curl --fail-with-body --silent --show-error --user admin:admin \
  --data-urlencode login=admin --data-urlencode previousPassword=admin \
  --data-urlencode "password=$password" "$SONAR_HOST_URL/api/users/change_password"
echo 'Créer le projet privé DocuFlow.'
curl --fail-with-body --silent --show-error --user "admin:$password" \
  --data-urlencode project=docuflow-ai --data-urlencode 'name=DocuFlow AI' \
  --data-urlencode mainBranch=main --data-urlencode visibility=private \
  "$SONAR_HOST_URL/api/projects/create" >/dev/null
token=$(curl --fail --silent --show-error --user "admin:$password" \
  --data-urlencode name=docuflow-ci --data-urlencode type=USER_TOKEN \
  "$SONAR_HOST_URL/api/user_tokens/generate" | jq -er '.token')
echo "::add-mask::$token"
printf 'SONAR_TOKEN=%s\n' "$token" >> "$GITHUB_ENV"
