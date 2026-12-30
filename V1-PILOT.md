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
