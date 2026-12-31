# Sprint 7.3 · Release guide

This is a private pilot. Use synthetic data. No payment credentials are needed. The production configuration explicitly disables Razorpay. It does not cancel any third-party mandates previously created. No new database schema or migration is required over Sprint 7.2.

## Review locally

Follow [the sandbox guide](SPRINT-7.md). Rebuild both images. Use the checks profile and the browser test in [the workflow](.github/workflows/portal.yml). Visit the home page, switch sample months, toggle Hindi, read /policies, sign up, generate and download both report types, edit business settings and check support and admin as separate accounts. Public search visibility defaults to off. The portal uses local assets and sends no analytics.

## CI and delivery

The portal workflow tests pull requests and pushes to main and feature/financial-saas-v1 using an isolated Compose project on an ephemeral runner. It runs PostgreSQL tests and Streamlit checks, builds both images, tests Chromium and validates the deployment template with temporary TLS material. Successful trusted branch builds package the tested images, deployment templates, revision and checksums in a seven-day artifact. Production rollout requires a separate operator action. No deployment secrets are needed by CI. Restrict repository and artifact access to authorised reviewers. Do not run pull requests on a host with production access.

## Prepare a staging host

1. Use a clean Linux amd64 host with Docker Compose v2, a dedicated DNS hostname, a valid TLS certificate chain and an external PostgreSQL database restored from a verified backup. Keep the original environment available. Run the [backup procedure](RELEASE-4.1.md) before any upgrade. Confirm that the restored copy has the Sprint 7.2 schema. The application health check requires all portal tables. The production containers never create tables.
2. From a successful trusted run, download the portal artifact and check REVISION against the reviewed GitHub commit. Run the following from the extracted directory.

```bash
sha256sum -c SHA256SUMS
docker load -i images.tar.gz
export RELEASE="$(cat REVISION)"
export DOMAIN=staging.example.invalid
export PORTAL_INDEX=no
cd deploy
umask 077
cp -n api.env.example api.env
```

3. Replace the example hostname. Supply private database settings in api.env and mount the issuing CA as postgres-ca.crt. Use the database's certificate hostname and a dedicated account with only the required table permissions. The API sets PGSSLMODE=verify-full. Store the full certificate chain and private key as tls/fullchain.pem and tls/privkey.pem. Keep all credentials outside version control. Allow inbound traffic only on 443. Nginx expects direct clients, so review client IP handling and rate limits before placing another proxy in front. Ensure exclusive HTTPS use before enabling the one-year HSTS policy.
4. Mail defaults to off. For a controlled SMTP test, use the [account setup](SPRINT-6.md) and a staging inbox. Do not configure live payments. Confirm that the test accounts and any operator UUIDs belong to staging. Check container image provenance and scan for vulnerabilities before promotion.
5. Validate and launch on staging only after the preceding checks.

```bash
docker compose -f compose.yaml config -q
docker compose -f compose.yaml up -d --wait
docker compose -f compose.yaml ps
curl --fail "https://$DOMAIN/api/health"
curl --fail "https://$DOMAIN/robots.txt"
```

6. Verify browser login and logout, expired sessions, report downloads, cross-account isolation and policy translations. Confirm no live checkout is available. Test SMTP and observe status codes, memory and database connection counts. Keep logs free of file contents, tokens and personal information. Configure host alerts, backup rotation and certificate renewal. Recreate the gateway after a backend address change or certificate replacement.
7. Keep PORTAL_INDEX=no on staging. Only set it to yes for an approved HTTPS public hostname after review of operator details, retention rules, support contact and policy content. Only the home and policies pages are in the public sitemap. Hindi is a client-side language preference with shared URLs.

## Rollback

Keep a copy of the previous verified release, including its deployment template, private settings and images. Stop incoming traffic, return to the prior template and image revision, recreate the services and gateway, and repeat the health and owner-isolation checks. Keep the database intact. This release does not require a database rollback. Never run volume removal or automatic database restore as part of code rollback.

## Verification boundaries

Local validation used disposable PostgreSQL 16, FastAPI, a production Next.js build, Chromium and a local Nginx TLS endpoint with a temporary certificate and loopback upstreams. The Compose files and workflow were validated separately. The workspace cannot access Docker's daemon socket. Verify the hosted workflow, container startup, external database TLS, DNS, real certificates and mail delivery before deploying. The policy pages describe pilot behaviour and need operator review before commercial use.
