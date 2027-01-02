#!/usr/bin/env bash
# Run from a verified release after provisioning a separate staging DB.
set -euo pipefail
cd "$(dirname "$0")"
: "${DOMAIN:?Missing staging DNS name}" "${RELEASE:?Missing image revision}"
[[ $DOMAIN =~ ^[a-z0-9][a-z0-9.-]*[a-z0-9]$ && $DOMAIN == *.* && $RELEASE =~ ^[a-f0-9]{40}$ ]] || exit 2
case "${STAGE_SEATS:-0}" in 0|2|5|10) ;; *) echo "Choose 0, 2, 5 or 10 seats"; exit 2;; esac
case "${STAGE_MAIL:-off}" in off|smtp) ;; *) exit 2;; esac
for file in api.env tls/fullchain.pem tls/privkey.pem postgres-ca.crt; do
  [[ -s $file ]] || { echo "Missing $file"; exit 2; }
done
cmd=(docker compose -p financial-staging -f compose.yaml -f staging.yaml)
"${cmd[@]}" config -q
for image in financial-api financial-web; do docker image inspect "$image:$RELEASE" >/dev/null; done
case "${1:-check}" in
  check) echo "Staging configuration and images present";;
  up)
    "${cmd[@]}" up -d --wait --wait-timeout 180 --pull never --force-recreate
    # Probe the named certificate and public routes without changing DNS.
    args=(--noproxy '*' --connect-to "$DOMAIN:443:127.0.0.1:8443" --fail --silent --show-error --retry 5 --retry-connrefused --max-time 15)
    if [[ -s gateway-ca.crt ]]; then args+=(--cacert gateway-ca.crt); fi
    curl "${args[@]}" "https://$DOMAIN/api/health" | python3 -c 'import json,sys; assert json.load(sys.stdin)["ok"] is True'
    curl "${args[@]}" -D - -o /dev/null "https://$DOMAIN/" | grep -i '^x-robots-tag:.*noindex'
    ;;
  stop) "${cmd[@]}" stop;;
  *) echo "Expected check, up or stop"; exit 2;;
esac
