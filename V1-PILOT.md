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
