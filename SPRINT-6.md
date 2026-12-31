# Sprint 6 · Accounts and subscriptions

> Historical setup. [Sprint 7](SPRINT-7.md) disables live payments in code. Follow its sandbox instructions on the current branch.

This is a private pilot. Keep real mail and payments disabled until staging acceptance. The original Streamlit application, calculation services and report snapshots remain in place.

## Upgrade

Follow [Sprint 5](SPRINT-5.md) for prerequisites and database settings. Use a separate checkout of feature/financial-saas-v1 and a restored test database first. Stop old portal processes, confirm DB_HOST and DB_NAME, then run from PowerShell.

```powershell
.\scripts\portal.cmd setup
.\scripts\portal.cmd initialize
.\scripts\portal.cmd api
# In another terminal
.\scripts\portal.cmd web
```

Initialization takes a backup before creating missing tables. Check the backup by restoring to an isolated database. The six additions are portal_identities, portal_challenges, portal_plans, portal_coupons, portal_subscriptions and portal_invoices. Existing accounts without identity rows start unverified and retain free reports and downloads. No migration assigns paid plans. To roll back before billing starts, return both services to Sprint 5 and leave the new tables intact. Once subscriptions exist, keep payment processing and webhook collection running during rollback. Rolling back code does not stop provider charges.

## Configuration

Set server variables privately at the repository root or in the process environment. Restart FastAPI after changes. Never expose secrets in Next.js public variables.

- PORTAL_ORIGIN is the exact web origin, locally http://localhost:3000. Use HTTPS outside local testing.
- Mail is off by default. Set PORTAL_MAIL=smtp with SMTP_SERVER, SMTP_PORT (default 587), SMTP_USERNAME, SMTP_PASSWORD and optionally SENDER_EMAIL. Use a STARTTLS test mailbox first. Sign up or request verification from the workspace. Links expire after 20 minutes, with a one-minute resend interval. Verification requires the current password. Recovery sets a new password and verifies the address. Both revoke sessions. Monitor mail logs for delivery errors.
- Verify the operator account first. Copy its account UUID from Settings, independently check the account and set PORTAL_ADMIN_IDS to that UUID. Separate multiple IDs with commas and no spaces. Restart and reload. Admin can create, edit and deactivate plans and coupons, inspect subscriptions and receipts, and suspend or restore customers. Suspension revokes sessions and requires recurring billing to be stopped first.
- Prices are integer INR paise. For example 49900 means ₹499. Codes use 2–32 uppercase ASCII letters, digits, underscores or hyphens. A coupon applies to one plan and discounts every cycle of new checkouts until its UTC expiry. Existing checkout links and subscriptions retain their terms. Deactivating a plan or coupon does not revoke existing links. Set the report allowance per UTC calendar month even for annual plans. Usage so far this month carries over.
- The language switch persists in this browser. Portal screens and account emails support English and Hindi. Business names retain the existing ASCII rule. Generated documents, some errors, gateway status values and the legacy operator app remain in English.

## Razorpay staging checklist

1. Use a separate test database and test merchant. Set RAZORPAY_MODE=test, RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET, RAZORPAY_WEBHOOK_SECRET and PORTAL_SELLER (short seller name). Billing defaults to off. Never reuse the webhook secret as the API secret.
2. Configure HTTPS POST /api/razorpay/webhook on the public staging origin. Preserve the raw body, Content-Length and X-Razorpay-Signature. Subscribe to subscription.charged, subscription.authenticated, subscription.activated, subscription.pending, subscription.halted, subscription.paused, subscription.resumed, subscription.cancelled, subscription.completed and subscription.expired. The signature is checked against the raw body. A browser redirect cannot activate access.
3. Create a plan and coupon. Sign in as a verified customer, review the recurring price and open hosted checkout. The pilot creates a dedicated remote plan per checkout with 12 monthly or 5 annual cycles. Return to Subscription and refresh after payment. Check the provider payment ID, exact INR amount, paid-through date and PDF. Replay a signed charge and verify one invoice. Verify another user cannot download it. Test renewal, failed payment and cancellation. Cancellation stops recurring charges while access lasts to the paid-through time.
4. For a stuck creating or review state, check the local subscription UUID shown in Admin against the portal note on Razorpay. Reconcile the remote plan, subscription and any charges manually before clearing a failed attempt. Avoid creating a second mandate. Investigate rejected events and retry after reconciliation. No automated refunds or dispute reconciliation are included.
5. Before live use, complete merchant testing, review invoice and tax requirements, configure monitoring, shared rate limits and backups, and verify SMTP delivery. PDFs are payment records, not GST tax invoices. Use a separate live deployment with HTTPS, live credentials, a distinct webhook secret and RAZORPAY_MODE=live. Do not change modes on a database with active subscriptions.

## Regression checks

Use an isolated environment with PORTAL_MAIL and RAZORPAY_MODE off. Point V1_TEST_POSTGRES to a disposable PostgreSQL SQLAlchemy URL. The commerce tests replace SMTP and gateway calls. The browser smoke test creates synthetic records and requires the running portal on localhost with a disposable database.

```powershell
$env:PYTHONPATH="."
python -m unittest api.test_portal api.test_commerce
python -m unittest discover -s tests
python tests/routes41.py
python tests/smoke_sprint4.py
npm --prefix portal run build
# With Playwright and Chromium installed
$env:PORTAL_BROWSER_TEST="1"
python tests/browser5.py
```
