# InsureInsight

Individual NYU Database Systems project by Yueyi Li. Part IV connects the Parts I–III insurance database and trained models to a working Python application.

## What runs

Customers submit eight health indicators, receive a simulated monthly quote, and accept a reviewed proposal. Reviewers approve, modify or reject proposals and issue accepted demonstration policies. Policy creation is one PostgreSQL transaction. Administrators import public or synthetic documents, inspect ML classifications, verify topics and labels, and deploy validated retraining candidates or roll back a text model.

The health classifier estimates the source dataset's diabetes-status target. It does not predict general health, future disease incidence or insured loss. Pricing is an explicitly fictional rule; this application does not provide actuarially validated prices or real insurance decisions. Text analysis supports document organization and retrieval and never changes an applicant's health score or premium.

## Connected web interface

The public frontend is published at https://yueyili128-stack.github.io/insureinsight-database-project/. Its business features require the separately deployed Python API; GitHub Pages cannot run Python or PostgreSQL. `web/config.json` selects the API origin. An empty origin is for same-origin local review only and does not indicate an online backend.

To run the browser interface locally on Linux, install `requirements.txt` and run `python scripts/run_api.py`. Choose a private application password, then open http://127.0.0.1:8000. The API reuses the existing ORM workflow and database; it does not add tables. The original Streamlit interface remains available below.

For containers, configure private `.env` values and run `docker compose -f compose.fullstack.yaml up --build -d`. The API listens on loopback port 8000. PostgreSQL has no public host port, and a separate worker uses the same durable database queue and object volume. HTTPS deployment instructions are in `deploy/README.md`. No credentials are included in the public repository.

The browser supports database-backed assessments, reviewed quotes, accepted policies, source-linked document retrieval, actual worker jobs and JSON/PDF quote downloads. The administrator's complete fictional case explicitly orchestrates delegated demo-customer actions and records an audit event. It is a classroom demonstration shortcut.

## Start on Linux

Use Python 3.12. Run from this folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/run_local.py
```

Choose a private password of at least 12 characters when prompted. Open http://127.0.0.1:8501. Demo accounts are `customer`, `customer2`, `reviewer`, and `admin`; all initially use the locally chosen password. These separate accounts demonstrate roles; this shared initial password is for a private classroom demonstration only. Existing accounts are not reset on restart. The launcher starts PostgreSQL, the worker and Streamlit and stops them when it exits. Runtime data persists under `runtime/`.

## Windows or an existing PostgreSQL server

Install Python 3.12, PostgreSQL client tools and Docker Desktop (or use a secured PostgreSQL 16 server). In PowerShell:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:POSTGRES_PASSWORD = Read-Host 'Choose database password'
docker compose up -d
$env:DATABASE_URL = 'postgresql+psycopg://insureinsight:' + [uri]::EscapeDataString($env:POSTGRES_PASSWORD) + '@127.0.0.1:5432/insureinsight'
python scripts/run_local.py
```

Ensure `psql` is on PATH. Set a separate application password at the prompt. Do not publish either password. The launcher initializes an empty database from the retained Part III snapshot and applies the additive Part IV migration. Use a dedicated empty database; it is not a migration tool for arbitrary existing installations. Stop Docker later with `docker compose stop`.

## Demonstrate the workflow

1. Sign in as customer. Use BMI 26, age band 8, general health 3, physical activity Yes, lifetime cigarettes No and the three medical history fields No. Select the first supported insurance product and $100,000 coverage. Submit fictional data.
2. Open Quotes. Sign out, sign in as reviewer, select the new quote, and approve it with a reason.
3. Sign in as customer and accept the reviewed quote. Sign in as reviewer and issue the accepted policy. Inspect Policies for the saved contract and premium.
4. As admin, open Documents and upload or paste a UTF-8 public or synthetic text of 20–100,000 characters, with a document key, title and provenance. The background worker classifies it and writes DocumentAnalysis to the database. Refresh and review it before customer retrieval.
5. Review at least five distinct current documents across at least two verified medical labels to queue retraining automatically. Inspect the job result, validation metrics and model version. Deploy a passing candidate explicitly as admin. Select the original p3-v1 model to roll back. Synthetic examples in tests prove software behavior, not medical accuracy.

Changed content under the same key creates a new immutable document version. Identical content is deduplicated. For automatic file intake, put UTF-8 `.txt` files into `runtime/inbox/`; the worker polls every two seconds and notices changed hashes. A standalone worker can run with `python scripts/worker.py`; `--once` supports a scheduler. Run only one local launcher per runtime directory.

## Verify and inspect

```bash
python scripts/verify.py
python scripts/benchmark.py
```

The isolated verification and benchmark scripts run on Linux/WSL using native PostgreSQL; the application also supports Windows with an external database. Tests use an isolated temporary PostgreSQL database. Evidence is in `docs/`. UI screenshot reproduction additionally needs Playwright and a compatible Chromium browser: `pip install playwright`, `playwright install chromium`, then `python scripts/capture_demo.py`. Set `CHROMIUM_PATH` only for a known local browser binary.

## Files and continuity

- `app.py`, `insureinsight/`: actual interface, ORM services, inference, authorization and worker.
- `sql/part4_migration.sql`: six additive tables; the inherited 46 tables become 52.
- `scripts/`, `tests/`: startup, isolated verification, screenshot reproduction and measurements.
- `docs/`: final report, architecture/schema diagrams and observed evidence.
- `prior/part1`, `prior/part2`, `prior/part3`: retained final models, reports, schemas, public datasets and model artifacts. Part IV directly restores the Part III snapshot, loads its final health/text models and reuses its frozen pricing rule and validation corpus. Earlier package suffixes are retained historical filenames; the current submission is Part IV for fall 2026.

No new paid Azure resources have been created. The requested West US 2 Basv2 two-core quota increase was unsuccessful, so the public frontend currently shows an explicit unavailable-backend status. The public project overview remains browsable. Part III's recorded Azure evidence remains historical. Runtime data, passwords, logs and local database files are excluded from Git and submission. Source attribution for public datasets is retained in the previous parts' data documentation.

## Operations and boundaries

This is a local classroom application with application-level role checks, hashed passwords, parameterized ORM queries, integrity hashes and append-only audit records. The native development database uses loopback trust authentication; never expose it to a network. Production would need TLS, identity federation, individual credentials, database roles, global rate limiting, monitoring, legally reviewed underwriting and separately validated models. Do not enter real private health information.

For backup, stop the app and worker, use `pg_dump` on the application database, and copy `runtime/objects` and `runtime/models` together with the dump. Restore the dump into a dedicated empty database and restore these two directories under the same runtime. Treat backups as sensitive and encrypted. The included Part III snapshot restores the original baseline only, not subsequently created Part IV records.
