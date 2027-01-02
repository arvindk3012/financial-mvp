# Sprint 11 · Controlled staging

The hosted rehearsal starts the release images behind Nginx on loopback with temporary certificates. It uses the synthetic browser database only. The job restores a PostgreSQL custom dump to a separate TLS server, compares account counts and ordered report content, checks HTTPS, indexing, denied and admitted registrations, cookie scope, empty history and payment mode, then removes the temporary stack. Mailpit tests run against the isolated Compose application before the backup. No persistent site, invitations, provider transactions or customer data are involved.

## Persistent staging

1. Use an isolated Linux host with Docker Compose v2 supporting !override, Bash, curl and Python 3. Restrict access to invited testers via VPN or a private access proxy. The gateway binds to 127.0.0.1:8443. Forward private port 443 to that socket without changing TLS SNI or Host. Use dedicated staging DNS and certificates. This gateway enables HSTS. Keep production DNS separate.
2. Check the trusted workflow artifact revision against the reviewed commit and verify SHA256SUMS. Compare the staging override and stage.sh with that commit. Load images with docker load -i images.tar.gz and pre-pull nginx:stable-alpine. Export RELEASE from REVISION and DOMAIN as the approved hostname. Run the remaining commands from deploy. Keep secrets outside version control.
3. Use a dedicated empty staging PostgreSQL database or a restored synthetic backup. Verify encrypted backup storage and restore to a separate target before changing a persistent installation. Set api.env from api.env.example with the staging database credentials, mount postgres-ca.crt and tls/{fullchain,privkey}.pem. Use gateway-ca.crt for a private issuer. Restrict secret permissions and verify that the API container can read its mounted CA. Use a migration account on staging only to run python -m api.schema with PGSSLMODE=verify-full and the issuing CA. This creates missing tables including workspace themes. Grant runtime access to the portal tables. No Sprint 11 schema changes are required.
4. Start closed. The script never migrates, seeds, restores or drops a database. Use a clean shell with no production variables or Compose overrides.

~~~bash
export STAGE_SEATS=0 STAGE_MAIL=off
bash stage.sh check
bash stage.sh up
~~~

5. Check /api/health, noindex, the sign-in page and that new registration fails. Confirm the private perimeter from an independent client. Review admin IDs and the catalogue with python -m api.beta. Do not apply pricing to a shared database. Keep AI and payments disabled. The stage overlay clears payment keys and prevents indexing.
6. Use a controlled staging inbox for SMTP. Set SMTP_SERVER, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD and SENDER_EMAIL privately, then set STAGE_MAIL=smtp. Confirm reset, expiry and revoked sessions. For Google, configure only staging OAuth test accounts and the exact HTTPS /api/google/callback. Validate linking, cancellation and returning login. Record operator, revision, time and pass/fail without tokens.
7. External provider sign-off is separate. Test OpenAI only on a disposable sandbox with explicit synthetic consent, a project spending limit and reviewed model rates. Verify metering, rate-limit fallback and redaction. Use the Sprint 7 sandbox with test-only Razorpay keys to check hosted checkout, signed activation, duplicate delivery, invoice, cancellation and refund. Never switch staging or production to live payments. Simulated cases do not establish provider sign-off.
8. Before inviting anyone, review dependency advisories including the Sprint 10 Pillow finding, keyboard navigation, screen readers, gradient contrast, mobile Hindi and privacy copy. Confirm backups, monitoring and the operator responsible for support. No real financial files during beta.

## Admission and rollback

Set PORTAL_BETA_EMAILS in api.env to exact comma-separated approved addresses. The list filters new registration only. It is not proof of email ownership. Keep private access controls in place and require verification for onboarding. After explicit launch approval set STAGE_SEATS to 2, then 5, then 10 and rerun bash stage.sh up at each change. Existing non-admin accounts count toward capacity. Existing users retain login when admission is paused. Review activation, first export, return visits, support issues and tenant isolation between cohorts. Never count test payments as revenue.

On privacy, payment or data integrity failure run bash stage.sh stop immediately and restrict the private ingress. Preserve the database and evidence. For a signup pause only set STAGE_SEATS=0 and rerun up. Roll back by loading the previous verified images, exporting their RELEASE and running up with the compatible staging configuration. Confirm totals and access again. Never replace a database in place during recovery.
