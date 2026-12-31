# Sprint 9 · Acquisition and monetisation pilot

Financial Analyzer Pro retains its existing identity and reporting engine. Live payments remain disabled. Use synthetic data. Affiliate amounts are test credits only. No external payout, live deployment or change to search visibility is part of this release.

## Upgrade

Back up and verify a restore before upgrading an existing database. For the [isolated Compose pilot](SPRINT-7.md), reuse its original S7_PASSWORD and project volume. Rebuild with `docker compose -f compose.sprint7.yaml up -d --build --wait`. For Windows follow the [setup and initialization instructions](SPRINT-5.md) to install the new Google dependency and add tables. For a separate staging database, run `python -m api.schema` with the migration role after backup and before switching the API and web images together. Check runtime grants on these additions.

- portal_welcome holds onboarding progress, attribution and the commission rate at signup.
- portal_partners holds invitation codes and affiliate decisions.
- portal_google_links and portal_google_flows hold provider identities and short-lived login challenges.
- portal_plan_changes holds the requested terms and provider plan for a pending change.

Existing users are not forced through onboarding. No existing tables or financial snapshots are rewritten. To roll back, reconcile any scheduled sandbox plan changes with the provider before switching to older images that cannot recognise those renewals. Leave tables and volumes intact.

## Customer journey

1. Open /demo in English or Hindi. Compare profit and cash flow for synthetic January–March figures and adjust outgoing costs. The demo uses no account, report allowance or external AI.
2. Create a workspace. The two-step setup saves a goal and opens the matching upload form or loan planner. Users may skip it. Google-created workspaces start as My business and can be renamed in Settings.
3. A verified user can create a link in Referrals. Attribution occurs only on a new signup carrying the code. It cannot be added later. The inviter gets one extra report per month per verified, unblocked referred account with a saved report, capped at five. The bonus is recalculated and never changes AI allowances.
4. Apply for affiliate participation from Referrals. A different verified administrator reviews the application and chooses 1–50 percent. The suggested 10 percent is editable. Only new signups after approval inherit that rate. First test charge only, rounded to paise. A processed refund removes that credit. A later rate change affects future signups. There is no cash payout or withdrawal.
5. Admin shows total accounts, referrals, setup completion and unique report creators. The rolling 12-month UTC table measures return usage as the fraction of prior-month report creators who also created a report that month. Viewing an old report does not count. Test buyers have a positive non-refunded payment. Net sales deduct processed refunds from the original sale month. Affiliate credits are shown separately. The current month is partial.

## Google sign-in

Google is hidden without GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET. Configure a web OAuth client and register the exact redirect URI `http://localhost:3000/api/google/callback` for the standard local pilot or `https://your-host/api/google/callback` for HTTPS staging. Set server variables privately and rebuild or restart the API. Keep query strings out of access logs. The flow checks browser binding, one-time state, PKCE, token verification, nonce and verified email. Existing accounts require sign-in with their current credentials and explicit linking in Settings using the same verified email. Google subjects are unique. Access and refresh tokens are not stored.

## Test plan changes

Use the [sandbox provider checklist](SPRINT-6.md) with test credentials only. Configure two active plans of the same billing frequency. The Subscription page offers upgrades and downgrades to verified active subscribers. Review the new recurring price and quota before confirming. Existing coupons do not transfer. The provider is asked to schedule the change at cycle end. Current access remains intact until a signed, captured INR renewal matches the new plan, amount and extended service period. Existing invoices retain their original terms. No immediate proration or frequency switch. If status is review, reconcile the provider schedule and local pending record before retrying. A provider rejection or timeout does not grant new entitlements.

## Launch validation

Run `docker compose -f compose.sprint7.yaml --profile test run --rm --build checks` on a disposable instance. The hosted workflow also exercises Chromium, the gateway and release packaging. API tests use simulated provider responses. Admin configuration indicators check settings only. Before a public launch, verify all of the following on a separate staging host.

- Complete real Google test-user signup, explicit link, login, cancellation and suspended-account checks.
- Verify SMTP links, a Razorpay sandbox cycle change in both directions, renewal reminder amount, failed charge, duplicate webhook and refund reconciliation.
- Check a new referral, an affiliate approval and a refunded first payment against the dashboard. Review incentive terms, fraud controls and any payout or tax process before enabling real rewards.
- Verify [deployment and rollback](SPRINT-7.3.md), certificates, database restoration, policy wording, support ownership and report isolation. Keep PORTAL_INDEX=no and RAZORPAY_MODE=off on production preparation hosts. This release does not enable live charging.
