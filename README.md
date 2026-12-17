# InsureInsight

[Part IV report](docs/Li_Part4_Report.docx) — generated from scripts/build_report.py.

Individual NYU Database Systems project by Yueyi Li. One web interface connects the Parts I–III insurance model and trained models to the Part IV workflow. The database remains at 52 tables.

## Two execution modes

- Public browser demonstration: https://yueyili128-stack.github.io/insureinsight-database-project/ . No password, no server charges. Select Customer, Reviewer or Admin. The frozen health forest runs in JavaScript; quote review and issuance are simulated in browser localStorage. Preloaded document search uses keyword matching. Model lab shows recorded evidence. This mode never writes PostgreSQL or runs training.
- Full local application: http://127.0.0.1:8000 after startup. The same web interface uses authenticated FastAPI endpoints, actual PostgreSQL transactions, TF-IDF retrieval and a separate document-analysis/retraining worker. Browser role switches are unavailable here.

The legacy Streamlit interface has been removed. Only public or fictional demonstration data is allowed. Health scores estimate concurrent prediabetes/diabetes in the source dataset; pricing is a fictional classroom rule. Document topics never alter a customer's score or premium.

## Recommended startup: Docker

Install Docker Desktop and Python 3. In the project root:

```powershell
python scripts/configure_docker.py
docker compose -f compose.fullstack.yaml up --build -d
```

The configuration script prompts privately for a password and generates a database password. Existing .env is retained. Open http://127.0.0.1:8000 and use customer, customer2, reviewer or admin with the chosen password. Initial builds and database restoration can take several minutes. PostgreSQL is not published to the host; the API is bound to loopback. Never commit .env or runtime data.

Check: docker compose -f compose.fullstack.yaml ps

Stop: docker compose -f compose.fullstack.yaml down

Restart: docker compose -f compose.fullstack.yaml up -d

Never add -v during a normal shutdown: named volumes preserve the database, documents and trained artifacts. See docs/Windows_Docker_Check.md for the automated acceptance check:

```powershell
python scripts/docker_smoke.py
```

This exercises real workflow transactions, worker analysis/training, container restart and persistence. A PASS is recorded only after actual execution on your Docker Engine. No cloud hosting is required.

## Alternative local startup

Python 3.12 on Linux/WSL can use the included loopback-only native PostgreSQL launcher:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/run_api.py
```

On Windows, prefer Docker. An existing dedicated PostgreSQL database can also be selected through DATABASE_URL; psql must be installed. Initialization restores the inherited Part III snapshot into an empty database and applies the additive Part IV migration. It is not a migration tool for arbitrary databases.

## Demonstration sequence

1. Customer: enter eight fictional health inputs and coverage, then create a quote.
2. Reviewer: approve, modify or reject with a reason. Original prices remain unchanged.
3. Customer: accept an approved or modified quote within 30 days.
4. Reviewer: issue the accepted policy. Repeating issuance returns the same policy.
5. Local staff: import public/synthetic documents, wait for worker classification, then review topics and optional training labels. Customers retrieve only approved current versions.
6. Local admin: at least five distinct current verified documents across two labels trigger a candidate training job. Inspect its validation result, then explicitly promote a passing model or roll back. The public browser never executes this step.

The shared web/assets/business_rules.json defines coverage, reviewed-price limits and expiry. Python Decimal and browser integer-cent pricing preserve monetary rounding. Source model thresholds and pricing bands remain frozen from Part III.

## Verification

Install requirements-dev.txt for native tests and document tools, then run:

```bash
python scripts/verify.py
node tests/browser_demo.test.mjs
python scripts/check_persistence.py
python scripts/benchmark.py
```

The PostgreSQL integration suite includes the same 15 workflow boundary cases used by JavaScript. Browser model and pricing fixtures check 516 inputs against Python, including tree-split boundaries. These checks do not establish clinical or actuarial validity. Docker verification and browser UI verification are recorded separately from computational tests.

## Files and submissions

- web/: the single interface, browser simulation engine and exported forest.
- insureinsight/: FastAPI, ORM services, inference, authorization and worker.
- sql/part4_migration.sql: six added tables over the inherited 46.
- prior/: final Parts I–III models, schemas, public data, model artifacts and cloud evidence. Several Part III files are direct runtime dependencies; do not delete this folder.
- docs/: report, design, test evidence and figures.
- scripts/ and tests/: setup, verification and reproducibility tools.

GitHub retains the complete source. The Brightspace ZIP is a slim report/evidence package and intentionally does not duplicate all source and raw datasets. The report clearly links to the repository. The full source release is separate and is the package to use for local Docker execution.

The identical CDC CSV is stored once at prior/part3/data/raw/cdc_indicators.csv. Run python scripts/restore_prior_data.py before independently executing the retained Part II collection scripts. Public-source attribution remains in prior/part3/data/Data_Sources.md and Sources.json.

## Boundaries and backup

No paid Part IV server has been created. Earlier Part II Storage and Part III cloud analysis remain historical evidence. Public Pages uses browser storage only. A restart of the local API invalidates bearer sessions, so sign in again; database records remain.

For a consistent backup, stop API and worker, use pg_dump for PostgreSQL, and retain the matching object/model volume. Restore into a dedicated empty database. Production would require individual credentials, identity federation, stronger database permissions, managed backups, monitoring and separately validated models.

### Reproduce the final database evidence

On Linux or WSL with requirements.txt installed, run `python scripts/capture_database_evidence.py`. It uses an isolated temporary native PostgreSQL database, executes the real workflow services, and writes the joined SQL, raw output and structured evidence to docs/. It does not connect to the owner Docker instance. The report distinguishes this fresh run from docker_acceptance.json.
