# Sprint 10 · Private beta release review

**Decision — internal rehearsal only.** Keep existing accounts, reports, subscriptions and plan settings. No schema migration is needed for this sprint. No customers have been invited. Use synthetic data only. Payments stay off or in test mode. A green build alone does not clear the launch gates below.

## Product review

| Surface | Evidence and remaining checks |
| --- | --- |
| Home | Tested demo periods, totals, pricing fetch, canonical metadata, CSP nonce and framing headers. Confirm the configured prices before invitations. |
| Demo | Switched to bank data, changed the scenario and followed the signup link. |
| Signup | Tested password registration, onboarding, referral attribution and cohort capacity. Google exchange is simulated. |
| Login | Tested return login, forgotten password navigation and access after the cohort fills. |
| Access | Verify and reset links use an allowlist and remove the token from browser history on load. Malformed fragments never request a password. Reopen the original email after a refresh. Test inbox delivery separately. |
| Policies | Checked three policy sections. Confirm seller, support contact, retention and refund terms before collecting customer data. |
| Workspace | Exercised setup, ledger and bank reports, history, downloads, account changes, referrals, support and Hindi billing. History queries fetch summary fields only. |
| Admin | Automated API coverage for roles, plans, offers, usage controls, service and growth. A verified operator must still review the rendered admin controls and keyboard navigation on staging. |
| Streamlit | Checked overview, uploads, profit and loss, email configuration, PDF, exports, history and settings. Tested login, bank data, reruns and simulated AI failure. |

Public route checks use Chromium at 390 px in English and Hindi. The workspace journey starts at 1380 px and continues at 390 px. Real devices, screen readers and Safari remain manual checks. Browser storage failure now leaves the language switch usable. Invalid successful JSON responses surface an error.

## Monthly catalogue

| Tier | INR | Reports | Default AI requests |
| --- | ---: | ---: | ---: |
| Free pilot | 0 | 10 | 5 |
| Starter | 199 | 30 | 30 |
| Professional | 499 | 100 | 30 |
| Business | 999 | 300 | 30 |

These are proposed test prices. Trial terms, referral credits and per-tier AI overrides are independent. Review taxes and margins before any commercial release. The default trial AI allowance is 15. No remote model is required.

Run inside the API environment on a reviewed **staging** database after the normal schema setup.

```sh
python -m api.beta
# Only after reviewing the preview and confirming the target
python -m api.beta --apply
python -m api.beta
```

Amounts in the preview are paise. Apply inserts only missing codes in one transaction. Existing codes, even inactive plans, keep their settings. Verify published terms at /api/pricing and in the dashboard. Disable unwanted new plans through admin. Never delete subscriptions or invoices to roll back. These commands do not contact Razorpay.

## Verification and capacity

Run the checks service in compose.sprint7.yaml with a disposable PostgreSQL database. The beta suite creates a random test schema on V1_TEST_POSTGRES and drops only that schema. It races 11 signups for 10 places, submits a sample ledger for each admitted owner, verifies isolation, tests existing login and measures five rounds each of profile, history and detail. Reproduce with `python -m unittest api.test_beta` in that environment.

Two local runs with ten clients and 150 successful timed reads each gave 35.4 and 18.8 requests/s, p50 232 and 419 ms, p95 533 and 1,099 ms. The slower run overlapped other work. These are in-process FastAPI timings with real PostgreSQL. They exclude network, registration, uploads and provider calls. Repeat through staging HTTPS on representative report sizes before expanding. Investigate sustained latency, errors and database pool waits. Any cross-account disclosure stops the pilot.

Production npm audit reported zero findings. Python verification used pip check and pip-audit on resolved versions, including transitive dependencies. The refresh includes multipart parsing, Starlette, Streamlit, PDF handling and image libraries. The PDF reader moved from PyPDF2 to pypdf. One finding remains on Pillow 13.0.0, CVE-2026-137940, with no patched version in the audit feed. No direct ImageMath call was found in application code. Review indirect use and retest when a fix ships. Keep untrusted image inputs out of the rehearsal. Re-scan the exact release image and record remediation or risk acceptance before external access.

## Staging gates

Record the build SHA, operator, UTC timestamp and pass or fail for each check. Do not record secrets, personal data or token-bearing URLs.

- **Google** — use test users and the exact HTTPS origin plus /api/google/callback. Verify new signup, returning login, explicit linking, denial, closed signup and replay rejection.
- **Email** — verify receipt, one-time verification and reset, expiry and old-session invalidation in a controlled inbox. The mail sink covers development only.
- **OpenAI** — leave PORTAL_AI off by default. For one authorised synthetic request use a budget-limited project, approved model and current input/output rates. Check consent, metering, quota rejection, fallback and redaction. Return to off.
- **Razorpay** — use only test credentials and a test webhook secret. Verify hosted subscription, signed activation, duplicate delivery, wrong amount rejection, invoice, coupon, plan change, cancellation and refund in the test dashboard. Revert to off. Never supply live keys.
- **Hosting** — budget USD 54/month for one Lightsail 4 GB Linux instance at USD 24 and a 2 GB standard managed database at USD 30. A high availability database at USD 60 raises the base to USD 84. [AWS price list](https://aws.amazon.com/lightsail/pricing/). Confirm region, supported PostgreSQL version, private networking and verified TLS CA compatibility before purchase. Add backups, tax, email, domain, monitoring, overages and model usage. A single app instance remains a failure point.
- **Recovery** — restrict ingress to the gateway, verify TLS and secrets, take an encrypted backup, restore into a separate database, compare report totals and row counts, and rehearse switching to the previous images. Keep the database intact.

## First ten customers

Use an access-restricted staging site. PORTAL_BETA_CAP is a total account ceiling excluding configured admin IDs, not an invitation list. Blank preserves open signup, 0 pauses new accounts and existing owners can still sign in. Count existing customers before setting it. Restart API replicas with identical settings. The cap serializes admission with a PostgreSQL transaction lock. Use a fresh beta environment for a cohort of exactly ten.

1. After sign-off, open two seats for assisted onboarding. Confirm verification, first report, export and support response.
2. Raise to five after reviewing errors and time to first report. Ask participants to compare a second report and review test pricing.
3. Raise to ten after checking capacity and recovery. Record activation, seven-day returns, test upgrade interest, support tickets and AI cost per active user. Keep simulated subscriptions separate from revenue.
4. Pause registration on a privacy incident, unexpected charge, incorrect totals or persistent failures. Turn off providers, preserve evidence and return to the last verified images.

Suggested invitation after approval — “Would you try Financial Analyzer with our sample ledger? The private beta is free. Please use only sample data and tell us where the first report or export was confusing.”
