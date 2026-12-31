# Sprint 7.1 and 7.2 · Local sandbox

**Live payments are disabled in the API.** Only test mode with an rzp_test_ key and the other required settings can call the provider. Keep this branch separate from a live merchant database. Turning off payment calls does not stop existing provider mandates.

## Start a separate Docker sandbox

Use Docker Desktop with Linux containers and Compose v2. From a clean checkout of feature/financial-saas-v1, open PowerShell. Keep the same local password for this volume on later starts.

```powershell
$env:S7_PASSWORD = [guid]::NewGuid().ToString("N")
docker compose -f compose.sprint7.yaml --profile test config -q
docker compose -f compose.sprint7.yaml up -d --build --wait
docker compose -f compose.sprint7.yaml --profile test run --rm --build checks
```

The project uses its own financial-s7_sandbox PostgreSQL 16 volume. Neither PostgreSQL nor the API publishes a host port. Next.js proxies API requests to FastAPI. No existing host database or .env file is mounted. Only use synthetic data. Preserve S7_PASSWORD privately. Stop with `docker compose -f compose.sprint7.yaml down` and keep the volume. For non-Docker upgrades follow the [backup and initialization procedure](SPRINT-5.md) on a restored copy first. Six new tables hold trials, trial settings, buyers, reminders, tickets and refunds. Existing report and invoice records are left intact.

## Exercise the portal

1. Open http://localhost:3000 and create a synthetic account. Open http://localhost:8025 to read the captured verification message. Verify, sign back in and check the account UUID in Settings. The inbox contains private reset links. Keep it local.
2. Set `$env:PORTAL_ADMIN_IDS` to the verified operator UUID and rerun the Compose up command. Open Admin and create an active plan and coupon. Prices are in paise. The public pricing section reads active plans. Choose a trial duration and monthly report cap. Zero days disables new trials. No pricing or trial offer is enabled automatically.
3. Create a second verified customer. Open Support & trials. Claim a trial, save synthetic billing details and submit a question. Reply and close from Admin. Trials are once per account before a subscription record exists, never auto-charge and retain their original quota. Paid access takes priority. The free pilot remains available after expiry.
4. For a merchant sandbox only, privately set S7_TEST_ID, S7_TEST_SECRET and S7_WEBHOOK_SECRET before starting Compose. Use the [Sprint 6 test events](SPRINT-6.md) with a controlled HTTPS relay restricted to POST /api/razorpay/webhook. Never expose the inbox or database. Verify an actual test checkout, renewal, failed payment, cancellation and invoice before release.
5. Request a full test refund in Support & trials. A different verified administrator can reject, approve or refresh pending requests. A refund does not cancel the mandate or remove report access. A review status means the provider result is uncertain. Reconcile by payment ID and invoice note before any manual action. No automatic resubmission, partial refunds or credit notes. Sandbox totals deduct processed refunds only.
6. The reminders service checks hourly for active test subscriptions ending within three days. Successful deliveries are recorded per subscription and period. A crash between SMTP delivery and commit can duplicate a message. For a manual check run `docker compose -f compose.sprint7.yaml exec api python -m api.reminders`.
7. To preview the optional second PDF page, configure GST_SELLER_ID, GST_ADDRESS, GST_SAC (six digits), GST_RATE_BPS (basis points) and save a buyer profile before a test charge. The worksheet assumes tax-inclusive prices and splits equal-state tax into CGST and SGST, otherwise IGST. It snapshots the inputs when the charge arrives. It is a draft, not a statutory invoice. Registration validation, territory-specific treatment, statutory numbering, credit notes, signature, e-invoicing and tax review remain outside this sandbox.

## Validation record

Compose v2.35.1 validated the configuration including the checks profile. The execution environment denied access to the Docker socket. Container builds, Mailpit wiring and Compose startup remain unverified. No merchant keys were available. Provider tests used simulated API responses and signed payloads.

Direct local checks used PostgreSQL 16, FastAPI, the Next.js production build and Chromium. The tests covered both portal languages, reports and downloads, customer and administrator permissions, trial expiry, public pricing, coupon calculations, refund state changes, reminders, GST worksheet generation, support and legacy Streamlit flows. A local SMTP receiver captured verification and reset links. A custom-format backup of an isolated database was restored to another database and its exported rows compared. No production data was used.

For repeatable non-container checks, follow the [Sprint 6 test setup](SPRINT-6.md) and include api.test_operations in the unittest command. Keep V1_TEST_POSTGRES pointed at a disposable server. The browser smoke test writes synthetic records.
