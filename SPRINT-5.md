# Sprint 5 • customer reporting pilot

The Next.js portal runs alongside the original Streamlit operator application. FastAPI imports the existing INR and bank calculations from services. Nothing in this sprint changes an existing application table, transfers old reports to new accounts or starts a delivery worker. Keep the pilot private and use synthetic data.

## Start on Windows

Use a separate checkout. Install Python 3.12, Node.js 24 with npm, Git and PostgreSQL. Ensure pg_dump and pg_restore are on PATH and compatible with the database server. Use a restored test database first.

```powershell
git clone --branch feature/financial-saas-v1 --single-branch https://github.com/arvindk3012/financial-mvp.git financial-mvp-s5
Set-Location financial-mvp-s5
.\scripts\portal.cmd setup
```

Setup installs requirements-api.txt into .venv-s5 and builds the locked frontend. Configure DB_HOST, DB_PORT, DB_USER, DB_PASSWORD and DB_NAME in a private .env at the checkout root. Process variables take precedence. The selected PostgreSQL database must already exist. Check the target before initialization.

```powershell
.\scripts\portal.cmd initialize
.\scripts\portal.cmd api
```

Initialization runs the Sprint 4.1 archive backup before the additive portal schema step. If either fails, stop and inspect the error. Backups default to FinancialMVP-backups in the current user's home directory. Verify by restoring to a separate blank database using [the release guide](RELEASE-4.1.md). Never commit credentials or database dumps.

In another terminal from the same checkout run:

```powershell
.\scripts\portal.cmd web
```

Open [the portal](http://localhost:3000) and [health check](http://localhost:3000/api/health). Use localhost consistently. The API binds to 127.0.0.1:8000, the web app to 127.0.0.1:3000. Streamlit can still run separately using scripts/windows.cmd start on port 8501 in its original environment. No changes are needed to existing operators.

If another web project uses port 3000, set PORTAL_ORIGIN=http://localhost:3100 in the API environment before starting it and run npm --prefix portal start -- --port 3100 instead of the web command. FINANCIAL_API overrides the internal API URL at Next build time. Do not include a trailing slash or path in either origin.

## Equivalent commands on Linux

Use two terminals after setting the same database configuration.

```bash
python3.12 -m venv .venv-s5
source .venv-s5/bin/activate
python -m pip install -r requirements-api.txt
python -m pip check
npm --prefix portal ci
npm --prefix portal run build
python scripts/release.py backup && python -m api.schema
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
# Terminal 2
npm --prefix portal start
```

## Customer acceptance checks

1. Register a synthetic account with a business name and a password of at least 12 characters and at most 72 UTF-8 bytes. The registration email is an unverified login identifier.
2. Select New report, Profit & loss. Choose the sample ledger CSV, map Date, Sales, Cost and Product, choose YYYY-MM-DD and confirm. Expect seven rows, INR 63,000 sales, INR 36,500 costs and INR 26,500 profit. The overall margin is 42.06%.
3. Select Bank cash flow. Use the bank CSV with Date, Description, Debit and Credit and DD/MM/YYYY. Expect INR 55,000 in, INR 22,000 out and INR 33,000 net. Categorization is heuristic and includes transfers.
4. Download each PDF and Excel workbook. Check that the ledger PDF shows monthly results and the workbook includes products. View the two entries in history. Repeating the same upload and mapping reopens the existing report, including its original title.
5. Rename the business under Settings, sign out and back in. Existing reports retain their original business name. An unrelated account should have no access to these records.

The portal accepts up to 5 MB, 10,000 data rows and 4–50 unique columns in UTF-8 CSV or the first XLSX sheet. Convert formulas to values. Remove subtotal rows and verify duplicate transactions. Files are parsed during inspection and resubmitted for calculation. Temporary upload buffers may spill to disk. Original file bytes and transaction descriptions are not archived by the application. No OpenAI calls or emails are made by the portal.

## API and data boundaries

| Interface | Behaviour |
| --- | --- |
| POST /api/register, /login, /logout | Password hashing, eight-hour sessions, session revocation |
| GET and PATCH /api/me | Profile, monthly usage, business display name |
| POST /api/inspect | Column names, row counts, repeated rows and digest |
| POST /api/reports | Revalidate input, check source fingerprint, calculate, reconcile and save |
| GET /api/reports and /api/reports/{id} | Owner-filtered history and report detail |
| GET /api/reports/{id}/download/{pdf or xlsx} | Recheck owner and regenerate from snapshot |

POST and PATCH requests require the configured Origin and X-Portal header with value 1. The browser receives an HttpOnly SameSite=Lax cookie restricted to /api. HTTPS origins enable Secure. Session tokens are stored as digests. Business ownership comes from the server-side session.

The only new tables are portal_accounts, portal_sessions and portal_reports. One account owns one workspace. Stored report data includes titles, product labels, business name, totals, category or product breakdowns, months, duplicate counts and a deduplication fingerprint. The free pilot allows ten new reports per UTC calendar month. Downloads and repeated identical submissions do not consume quota. The account row is locked during the quota update. No paid plan or payment collection is enabled.

## Verification and rollback

Run the legacy tests with python -m unittest discover -s tests. Set V1_TEST_POSTGRES only to a disposable PostgreSQL SQLAlchemy URL with schema creation rights, then run python -m unittest api.test_portal. Each case uses a rolled-back schema. Without that variable the portal database tests skip. Run tests/routes41.py and tests/smoke_sprint4.py with the checkout root on PYTHONPATH. For the optional browser smoke test install Playwright and Chromium in a test environment, run both servers on their default ports against a disposable database, set PORTAL_BROWSER_TEST=1 and run python tests/browser5.py. The browser test creates an account and saves two sample reports.

Stop both portal processes to roll back. Preserve the three portal tables and their backups. The Sprint 4.1 operator checkout can continue independently. Never replace current data with a rehearsal archive.

Before exposing the service publicly, complete verified email and password recovery, distributed rate limiting, HTTPS gateway and upload limits, retention and account deletion controls, monitoring, and independent access-control review. Current throttling is per API process. Authorization is enforced in the application. The operator application remains private. The subscription screen is a usage display only.
