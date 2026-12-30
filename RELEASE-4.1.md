# Financial MVP • V1 Sprint 4.1 release candidate

Branch `feature/financial-saas-v1` based on `89db804`. This is a local pilot candidate, with no hosted rollout, merge or scheduled task. Use [the operator guide](V1-PILOT.md) for credentials, business scopes and optional delivery.

## Windows quick start

Use a new checkout to leave any existing folder, database and .env untouched. Install Git, the Python 3.12 launcher and PostgreSQL client tools (pg_dump and pg_restore matching the server major version). Java is optional for the Tabula fallback.

```powershell
git clone --branch feature/financial-saas-v1 --single-branch https://github.com/arvindk3012/financial-mvp.git financial-mvp-rc41
Set-Location financial-mvp-rc41
.\scripts\windows.cmd setup
.\scripts\windows.cmd start
```

Setup creates or reuses .venv-rc41, installs packages and runs local checks. It never writes .env or upgrades the application database. The local preview can run without database access. Open [the dashboard](http://127.0.0.1:8501). Use only synthetic data until you have verified the intended database, account mode and access controls.

## Database rollout

1. Keep an independent copy of local configuration and any user files. Stop the app and delivery worker. Use a restored test database first. Verify DB_HOST, DB_PORT, DB_USER, DB_PASSWORD and DB_NAME in the environment or local .env. Existing process variables override .env. Do not commit credentials. Check the target with your database administrator if it is shared.
2. Run the following from the repository root. The standalone backup is optional because upgrade also makes its own backup.

```powershell
.\scripts\windows.cmd backup
.\scripts\windows.cmd upgrade
.\scripts\windows.cmd test
.\scripts\windows.cmd start
```

The backup command creates a unique PostgreSQL custom archive under FinancialMVP-backups in your home directory. Override with V1_BACKUP_DIR outside the checkout. Restrict access to the directory. The archive contains private data and is not encrypted by the script. Failed exports may leave .partial files. Only use a completed .dump. Roles and server configuration require a separate backup.

Upgrade first checks archive readability with pg_restore, then creates missing tables in a transaction. It checks mapped column names and existing row counts, and rolls back schema work on failure. It does not rewrite old rows, infer ownership, repair incompatible types, reset tables or remove legacy files. A complete Sprint 4 database needs no new tables for 4.1.

For restore rehearsal, create a separate empty database with the appropriate owner. Substitute the actual host, user, port, database name and absolute archive path. Never use an active application database as the restore target.

```powershell
pg_restore --exit-on-error --single-transaction --host localhost --port 5432 --username YOUR_USER --dbname EMPTY_REHEARSAL_DB "C:\path\verified.dump"
```

Compare key IDs, counts, role access and sample reports in the restored copy. On rollback, stop writes, return to the earlier checkout and its virtual environment, retain the additive tables, and reconcile new writes before any database replacement. Do not enable a delivery worker in a rehearsal database.

## Demonstration

- In Profit & loss, use [ledger.csv](samples/ledger.csv), map Date, Sales, Cost and Product, select YYYY-MM-DD and confirm. Expect seven rows, INR 63,000 sales, INR 36,500 costs and INR 26,500 profit. January 2025 is deliberately separated from January 2026. Missing months must not form a month-over-month pair.
- In Bank cash flow, use [bank.csv](samples/bank.csv), map Date, Description, Debit and Credit with DD/MM/YYYY. Inflows total INR 55,000 and outflows total INR 22,000. A March closing balance of INR 33,000 projects INR 66,000 at June end under the trailing-average assumption.
- In Upload & Analyze, load the ledger once and regenerate a report. Changing a widget must not duplicate the upload record. Try PDF, Excel, HTML and PowerPoint. Include raw rows only where intended. PDF tables are previews. Use Excel for complete detail.

## Audit results

| Area | Evidence and fixes |
| --- | --- |
| Dashboard | Tested sign-in, sign-out, duplicate review, downloads, interactive chart, bank scenario and settings access. |
| Upload and analysis | Tested reruns, simulated AI failure and report creation. Fixed duplicate records, incorrect period selection, raw-row controls, prompt reuse, file/date filters and sorting. PowerPoint now produces a real presentation. Custom section labels describe requested sections and do not provide new financial calculations. |
| P&L | Verified category, multi-factor and monthly totals. Growth excludes missing or nonpositive baselines. CAGR uses elapsed calendar months. |
| Email | Fixed grouped report rendering, attachment MIME headers, TLS checks and partial recipient failure reporting. Local authenticated STARTTLS sandbox received one synthetic PDF. The scheduled worker was tested with a collector. No external provider message sent. |
| PDF | Fixed ambiguous DataFrame truth evaluation and text-only extraction. Tested generated text PDF. No OCR or comprehensive bank-layout validation. |
| Export | Checked combined data in PDF, XLSX, CSV, HTML and JSON. Tested Excel literal cells, CSV escaping, PDF preview labels and readable PowerPoint slides. |
| History | Tested scope boundaries, history details, immutable approvals, member changes and duplicate job suppression. |
| Settings | Database check executes SQLAlchemy text. AI test checks the provider result. Entered test credentials do not update .env. Export preferences are session-only. Theme, automatic mapping and default analysis type remain previews. |

## Verification limits

Clean Linux Python 3.12 environment, dependency check, 27 unit and integration tests, Streamlit AppTest checks for all eight routes with simulated navigation, PostgreSQL 16.2 workflow tests in rolled-back schemas, plus backup, upgrade and restore of a synthetic record in separate disposable databases. The test harness does not click every browser control or verify visual rendering. Provider tests used synthetic responses and a local SMTP sandbox. Windows command execution, live OpenAI credentials, production SMTP, Java extraction and deployment-specific configuration still need validation. Set OPENAI_MODEL to a model available to the configured account.

For an optional PostgreSQL test run, point V1_TEST_POSTGRES only to a disposable SQLAlchemy PostgreSQL URL with permission to create temporary test schemas. Without that setting the workflow suite uses SQLite. Keep V1_ENABLE_DELIVERY disabled for testing. The new backup scripts use the DB_* configuration independently of V1_TEST_POSTGRES.
