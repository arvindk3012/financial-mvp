#!/usr/bin/env bash
# Validate in a disposable directory without reading operator credentials.
set -euo pipefail
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp deploy/compose.yaml deploy/gateway.conf.template "$work/"
cd "$work"
export DOMAIN=example.invalid RELEASE=validation PORTAL_INDEX=no
touch api.env postgres-ca.crt
mkdir tls
openssl req -x509 -nodes -newkey rsa:2048 -days 1 -subj "/CN=$DOMAIN" -keyout tls/privkey.pem -out tls/fullchain.pem 2>/dev/null
docker compose -f compose.yaml config -q
docker run --rm --add-host=api:127.0.0.1 --add-host=web:127.0.0.1 \
  -e DOMAIN -e 'NGINX_ENVSUBST_FILTER=^DOMAIN$' \
  -v "$PWD/gateway.conf.template:/etc/nginx/templates/default.conf.template:ro" \
  -v "$PWD/tls:/etc/nginx/tls:ro" nginx:stable-alpine nginx -t

# Only the hosted synthetic integration job has the disposable source stack.
if [[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted ]]; then
  cd "$OLDPWD"
  bash scripts/rehearse-stage.sh
fi
