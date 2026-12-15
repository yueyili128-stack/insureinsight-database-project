# InsureInsight

Individual NYU Database Systems project by Yueyi Li. Part IV connects the Parts I–III insurance database and trained models to a working Python application.

## What runs

Customers submit eight health indicators, receive a simulated monthly quote, and accept a reviewed proposal. Reviewers approve, modify or reject proposals and issue accepted demonstration policies. Policy creation is one PostgreSQL transaction. Administrators import public or synthetic documents, inspect ML classifications, verify topics and labels, and deploy validated retraining candidates or roll back a text model.

The health classifier estimates the source dataset's diabetes-status target. It does not predict general health, future disease incidence or insured loss. Pricing is an explicitly fictional rule; this application does not provide actuarially validated prices or real insurance decisions. Text analysis supports document organization and retrieval and never changes an applicant's health score or premium.

## Connected web interface

GitHub Pages is a free, passwordless interactive browser demonstration: https://yueyili128-stack.github.io/insureinsight-database-project/. Open the website and choose Customer, Reviewer or Admin from the demo role selector. Submit eight fictional health indicators, create a simulated quote, review it, accept it and issue a simulated policy. Records persist only in this browser’s localStorage and can be reset or downloaded as JSON. This is not authentication or a database write. The exported frozen 160-tree forest runs directly in JavaScript; 516 Python/browser parity cases passed with maximum absolute probability error 2.22e-16. Documents use a preloaded 12-document library and browser keyword matching; the Model lab shows recorded evaluation/training evidence and never pretends to retrain.

The full local application at http://127.0.0.1:8000 retains authenticated Python API operations, actual PostgreSQL writes, TF-IDF retrieval, document analysis and worker retraining. No continuously hosted API or new Azure server is used. GitHub Pages cannot run Python or PostgreSQL. To preview browser mode locally, serve web/ as static files and append ?mode=demo.

## Recommended local Docker startup

Install Docker Desktop (Windows/macOS) or Docker Engine with Compose (Linux), then run from this project folder:

```bash
python scripts/configure_docker.py
docker compose -f compose.fullstack.yaml up --build -d
```

The setup script uses Python 3 standard-library modules only, prompts privately for an application password and generates a database password. It refuses to overwrite an existing `.env`. Open http://127.0.0.1:8000 and sign in with `customer`, `customer2`, `reviewer` or `admin` using the chosen password. The first build downloads dependencies and initializes the inherited database; allow several minutes. Check readiness with `docker compose -f compose.fullstack.yaml ps` and logs with `docker compose -f compose.fullstack.yaml logs --tail=100 api worker`.

The API is loopback-only, PostgreSQL has no published port, and a separate worker shares durable database and object volumes. Stop with `docker compose -f compose.fullstack.yaml down`; do not add `-v`, which deletes persisted data. Start again with `docker compose -f compose.fullstack.yaml up -d` to inspect saved records. Never commit `.env` or runtime data. See `docs/Local_Startup.md` for a review checklist and persistence verification.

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
python scripts/check_persistence.py
node tests/browser_demo.test.mjs
```

The isolated verification and benchmark scripts run on Linux/WSL using native PostgreSQL; the application also supports Windows with an external database. Tests use an isolated temporary PostgreSQL database. Evidence is in `docs/`. UI screenshot reproduction additionally needs Playwright and a compatible Chromium browser: `pip install playwright`, `playwright install chromium`, then `python scripts/capture_demo.py`. The video is a labeled screenshot walkthrough; reproduce it with `python scripts/build_walkthrough.py` (requires ffmpeg). Set `CHROMIUM_PATH` only for a known local browser binary.

## Files and continuity

- `app.py`, `insureinsight/`: actual interface, ORM services, inference, authorization and worker.
- `sql/part4_migration.sql`: six additive tables; the inherited 46 tables become 52.
- `scripts/`, `tests/`: startup, isolated verification, screenshot reproduction and measurements.
- `docs/`: final report, architecture/schema diagrams and observed evidence.
- `prior/part1`, `prior/part2`, `prior/part3`: retained final models, reports, schemas, public datasets and model artifacts. Part IV directly restores the Part III snapshot, loads its final health/text models and reuses its frozen pricing rule and validation corpus. Earlier package suffixes are retained historical filenames; the current submission is Part IV for fall 2026.

The final delivery intentionally uses local execution plus a passwordless browser demonstration. No new paid Part IV Azure hosting resources were created. Part II Azure Storage and Part III recorded cloud-analysis evidence remain in `prior/`; those artifacts do not imply an online Part IV API. Runtime data, credentials and database files are excluded from Git and submission. Dataset attribution remains in the retained data documentation.

## Operations and boundaries

This is a local classroom application with application-level role checks, hashed passwords, parameterized ORM queries, integrity hashes and append-only audit records. The native development database uses loopback trust authentication; never expose it to a network. Production would need TLS, identity federation, individual credentials, database roles, global rate limiting, monitoring, legally reviewed underwriting and separately validated models. Do not enter real private health information.

For backup, stop the app and worker, use `pg_dump` on the application database, and copy `runtime/objects` and `runtime/models` together with the dump. Restore the dump into a dedicated empty database and restore these two directories under the same runtime. Treat backups as sensitive and encrypted. The included Part III snapshot restores the original baseline only, not subsequently created Part IV records.

## Submission data deduplication

The ZIP stores the identical full CDC CSV once at `prior/part3/data/raw/cdc_indicators.csv`. Before running the retained Part II scripts independently, run `python scripts/restore_prior_data.py` to recreate their original CSV path with an integrity-checked copy. Source metadata and cloud evidence retain their original historical paths. This does not affect Part IV execution.
