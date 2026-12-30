# V1 operator pilot

Use synthetic data in a private development instance. This branch does not implement authenticated tenants. Never expose it as a shared customer service.

## Setup (PowerShell, Python 3.12)
Use a new virtual environment and a disposable PostgreSQL database or restored copy. Keep existing .env and uploads outside Git. Check the configured database name before initialization. Install Java if using Tabula PDF extraction.

    py -3.12 -m venv .venv-v1
    .\.venv-v1\Scripts\Activate.ps1
    python -m pip install -r requirements.txt
    python -m unittest discover -s tests
    python -m database.init_db
    python -m streamlit run app.py --server.address 127.0.0.1

Set DB_USER, DB_PASSWORD, DB_HOST, DB_PORT and DB_NAME in the local environment. An OpenAI key is optional for P&L. Do not send confidential information to external services.

## History upgrade
Back up and test restore first. The existing create_all initializer adds upload_scopes on an initialized database. It does not assign or rewrite existing uploads. Unassigned legacy records remain stored but invisible to scoped history. Never bulk-assign them. Verify ownership separately before an operator maps a legacy upload ID to a scope. Compare original table counts before and after initialization. On failure stop writes, switch back to the previous version privately and retain the side table. Earlier builds show global history.

By default each Streamlit session has separate history, so refreshing can hide prior results. For a dedicated private single-business installation only, set V1_OPERATOR_SCOPE to a stable unique business identifier before launch. Every visitor to that instance would share that scope. Successful AI answers and P&L summaries are recorded per action, not complete reports. If saving fails, the UI warns and retains the result for the current session.

## Acceptance check
Import 51 rows and compare full totals to source, then select sales and costs explicitly. For multiple components verify no totals duplicate detail. Verify exports, reopen history, and compare an independent session. Test actual PostgreSQL permissions, existing backups, PDF ingestion and sandboxed provider delivery before using client data. Reviewer approvals, paise arithmetic, identity, secure hosted delivery and duplicate-submit protection remain separate work.

## Review sprint • private testing only

Install the updated requirements first. Back up and verify a restored development copy before running python -m database.init_db against that copy. The initializer adds inr_report_versions without altering prior rows. If it is absent the dashboard still supports drafts. The application never automatically transfers old history to a new account.

For the existing local mode leave V1_ACCOUNTS unset and bind only to localhost. This preserves the previous operator workflow and gives the local operator approval rights. With no stable scope, approvals are only visible in the originating session. Do not reuse a local scope starting with business:.

For account mode set V1_REQUIRE_LOGIN=1 in the service environment independently of the account secret. Missing or malformed account configuration then blocks login. Supply V1_ACCOUNTS through a private environment variable as a JSON object. Do not commit it. Example structure with a placeholder:

    {"reviewer1":{"business":"demo","role":"reviewer","hash":"REPLACE_WITH_BCRYPT_HASH"}}

Generate each hash locally with a unique password of at most 72 UTF-8 bytes:

    python -c "import bcrypt,getpass; print(bcrypt.hashpw(getpass.getpass().encode(),bcrypt.gensalt(12)).decode())"

Restart after changing accounts. A business ID selects shared history and approvals. Never reuse it across unrelated businesses. All roles can analyze and export drafts. Reviewers and admins can approve. Only admins can open settings. Sign out before switching users. The 30-minute inactivity check runs on the next interaction. This is application-level filtering, not PostgreSQL row-level security. Keep access private. Public deployment requires separate identity and infrastructure review.

The dashboard counts exact repeat rows without removing them. Inspect the preview, confirm repeats only if legitimate, and verify mapped columns. A reviewer opens the same original file, confirms mapping, and approves the calculated report. The saved snapshot includes aggregate results, product labels, mapping, row counts, reviewer and file digest. It excludes file bytes and AI text. Identical approvals reuse the original version. Corrections append a snapshot. Approved exports are regenerated from saved data. Use Approved INR reports to load the most recent 100 versions. Draft downloads remain available.

Legacy AI text now masks common email, payment ID, numeric identifier, PAN and IFSC patterns. This cannot reliably remove names, addresses or all identifiers. Keep live data out of AI, logs and email during testing. The new dashboard AI action only uses aggregate amounts and counts.

Run python -m unittest discover -s tests. Before wider testing, exercise approval, history, logout and business separation against disposable PostgreSQL. Roll back by stopping writes and switching back privately, retaining both additive tables. Earlier versions lack the login gate.

## Sprint 4 • bank analysis and operations

Use Python 3.12 and the existing requirements. Start on a restored test copy. Back up first and confirm the environment points at the intended test database. Run python -m database.init_db once to add pilot_business_profiles, pilot_members and pilot_deliveries. No existing rows need conversion. Stop the worker before reverting code and retain the added tables and pending jobs. Old approved snapshots keep the original default branding.

### Dashboard

Choose Bank cash flow. Map date, description, debit and credit in a single INR account export. Each row needs one positive amount and a blank or zero counterpart. The app accepts CSV and the first Excel sheet up to 10 MB. Review exact duplicates. Categories are keyword suggestions. Outflows include transfers and loan payments, so they do not measure accounting expenses. Enter the last closing balance for a three-month scenario based on three consecutive complete months. The app cannot verify month completeness. Bank data is not written to report history.

Business settings controls the report name, logo, margin alert, outflow threshold and reserve. Use a stable scope or named business account for persistence. Pilot PDF names use printable ASCII and logos must be PNG or JPEG up to 1 MB and 4 megapixels. New approved snapshots retain the branding at approval.

### Member management

Keep V1_REQUIRE_LOGIN=1 and a bootstrap admin in V1_ACCOUNTS for each business. Enable V1_MANAGED_USERS=1 after initialization. Business settings lets each admin create operators or reviewers, change roles, reset passwords and disable accounts without removing data. A member named sam under demo signs in as demo/sam. Configuration accounts remain controlled by the deployment operator. Changes are checked at the next Streamlit interaction.

### One-time scheduled reports

Set V1_RECIPIENTS in the service environment to a JSON map such as {"business:demo":["reports@example.invalid"]}. Use addresses approved by the business. Only an admin can schedule an existing approved INR version. Enter Indian time. The queue shows UTC. Pending jobs can be cancelled. The worker checks scope and the recipient list again, generates PDF and Excel from that snapshot, and sends both through STARTTLS SMTP.

Delivery is off by default. Only after testing with a sandbox, set V1_ENABLE_DELIVERY=1 for the worker process and configure SMTP_SERVER, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD and optionally SENDER_EMAIL. Run python -m services.delivery once per minute via Task Scheduler or cron from the project directory using the same database and recipient configuration. No scheduler is installed automatically. Processing and needs_review jobs are never automatically resent. Check provider records before scheduling replacements. This does not control the existing manual email action.

### Verification

Run python -m unittest discover -s tests and, with the project root on PYTHONPATH, python tests/smoke_sprint4.py. The workflow tests default to in-memory SQLite. Set V1_TEST_POSTGRES to a disposable PostgreSQL SQLAlchemy URL with schema creation permission to run those tests in a temporary schema inside a rolled-back transaction. They use an in-memory message collector with no SMTP connection.
