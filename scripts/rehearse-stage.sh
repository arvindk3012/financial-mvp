#!/usr/bin/env bash
# CI only. All source data is synthetic. Never take a dump of an operator database.
set -euo pipefail
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted ]]
export RELEASE="$GITHUB_SHA" DOMAIN=stage.example.invalid STAGE_SEATS=5 STAGE_MAIL=off
for service in api web; do
  docker tag "$(docker compose images -q "$service")" "financial-$service:$RELEASE"
done
umask 077
work=$(mktemp -d)
db="restore-$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT"
cp deploy/{compose.yaml,staging.yaml,stage.sh,gateway.conf.template} "$work/"
stage=(docker compose -p financial-staging -f "$work/compose.yaml" -f "$work/staging.yaml")
cleanup(){
  docker rm -fv "$db" >/dev/null 2>&1 || true
  "${stage[@]}" down >/dev/null 2>&1 || true
  rm -rf "$work"
}
trap cleanup EXIT
# Compare the complete ordered report JSON, owners and account counts after restore.
query="SELECT (SELECT count(*) FROM portal_accounts),count(*),md5(string_agg(row_to_json(r)::text,',' ORDER BY id)) FROM portal_reports r"
before=$(docker compose exec -T db psql -U postgres -d sandbox -Atc "$query")
[[ $before =~ ^[1-9][0-9]*\|[1-9][0-9]*\|[0-9a-f]+$ ]]
docker compose exec -T db pg_dump -U postgres -Fc sandbox >"$work/synthetic.dump"
unset COMPOSE_FILE
cd "$work"
mkdir tls
certificate(){
  openssl req -x509 -nodes -newkey rsa:2048 -days 1 -subj "/CN=$1" \
    -addext "subjectAltName=DNS:$1" -keyout "$2" -out "$3" 2>/dev/null
}
certificate "$DOMAIN" tls/privkey.pem tls/fullchain.pem
cp tls/fullchain.pem gateway-ca.crt
certificate restored postgres.key postgres-ca.crt
chmod 644 postgres-ca.crt
export POSTGRES_PASSWORD="$(openssl rand -hex 24)"
cat >api.env <<ENV
DB_HOST=restored
DB_PORT=5432
DB_NAME=stage
DB_USER=postgres
DB_PASSWORD=$POSTGRES_PASSWORD
PORTAL_BETA_EMAILS=invited@example.com
ENV
bash stage.sh check
"${stage[@]}" create --pull never
docker run -d --name "$db" --network financial-staging_default --network-alias restored \
  -e POSTGRES_PASSWORD -e POSTGRES_DB=stage -v "$PWD/postgres.key:/db.key:ro" \
  -v "$PWD/postgres-ca.crt:/db.crt:ro" --entrypoint bash postgres:16-bookworm \
  -ec 'install -o postgres -m 600 /db.key /tmp/db.key
       exec docker-entrypoint.sh postgres -c ssl=on -c ssl_cert_file=/db.crt -c ssl_key_file=/tmp/db.key' >/dev/null
for i in {1..40}; do
  if docker exec "$db" pg_isready -h 127.0.0.1 -U postgres -d stage >/dev/null; then break; fi
  sleep 1
done
docker exec -i "$db" pg_restore -U postgres -d stage --exit-on-error --single-transaction <synthetic.dump
after=$(docker exec "$db" psql -U postgres -d stage -Atc "$query")
[[ $before == "$after" ]]
echo "Restored PostgreSQL accounts and complete report comparison passed"
bash stage.sh up
base="https://$DOMAIN"
request=(curl --silent --show-error --max-time 10 --noproxy '*' --cacert gateway-ca.crt
  --connect-to "$DOMAIN:443:127.0.0.1:8443" -H "Origin: $base" -H "X-Portal: 1" -H "Content-Type: application/json")
signup(){
  "${request[@]}" -o /dev/null -w '%{http_code}' -c cookies -d "{\"email\":\"$1@example.com\",\"business\":\"Synthetic beta\",\"password\":\"$password\"}" "$base/api/register"
}
password=$(openssl rand -hex 24)
[[ $(signup excluded) == 403 ]]
[[ $(signup invited) == 201 ]]
grep -q $'\tTRUE\t.*fm_session' cookies
"${request[@]}" -fb cookies "$base/api/billing" | python3 -c 'import json,sys; assert json.load(sys.stdin)["mode"]=="off"'
"${request[@]}" -fb cookies "$base/api/reports" | python3 -c 'import json,sys; assert json.load(sys.stdin)==[]'
[[ $("${request[@]}" -o /dev/null -w '%{http_code}' "$base/api/me") == 401 ]]
echo "HTTPS staging, invitation, session isolation and payment-off checks passed"
