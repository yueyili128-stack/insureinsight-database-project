# InsureInsight Part III submission

Start with Li_Part3_Report_Simplified.docx. This compact submission preserves the final design, executable models, raw inputs, core training code and actual evidence. The 159-file development archive is retained separately; it does not need to be uploaded with this ZIP.

## Contents

model/ contains the editable draw.io physical model, a zoomable PDF, data dictionary, actual deployed column types and relationship list. sql/database_snapshot.sql contains the complete populated PostgreSQL schema, including constraints, triggers, indexes, views and twenty current demonstration quotations. sql/08_business_queries.sql contains inspection queries.

models/ contains only the selected eight-input health model, local medical-text model, completed Azure text model and the health model card. Different local/cloud text training partitions justify retaining both text artifacts. model_registry.json records the three selected artifact versions and hashes. No historical or comparator model duplicates are included.

results/Evaluation.json consolidates measured local health/text metrics, split design, candidate/sample-size comparisons, thresholds, calibration records, confidence intervals, performance plans, cloud receipts and historical validation logs. Its top-level keys retain original relative filenames, for example results/health_revision/test_comparison.json and evidence/database_validation.json. This is a data consolidation, not a new experiment. Bulky row-by-row prediction exports and redundant PNG charts are omitted; their hashes are recorded where applicable and training code regenerates the local outputs. results/sample_quotes.csv and end_to_end_trace.json show actual demonstration outputs.

data/ contains the raw sources needed by the final local training scripts, the original 5000-row derivative needed to account for historical split overlap, two original public text snapshots, and clearly labeled synthetic business fixtures. Sources.json records included source/model hashes. Data_Sources.md and the original medical README preserve attribution and license information. The unrelated 520-row questionnaire and unused source metadata are omitted.

src/ contains only health training/evaluation, text training, simulated quote rules, business-text routing/retrieval and the compact run_demo.py. Model/report/diagram builders, obsolete submission helpers and the full development test suite are omitted. workflow/ contains the business process PDF and use cases; architecture/ contains the reference architecture PDF and governance explanation. cloud/ contains the actual Azure analysis script, job configuration and its model dependency versions. Do not submit another cloud job merely to inspect this package; it can incur charges.

## Run the included demonstration

Use Python 3.12 in a virtual environment and install requirements.txt. From this directory run:

    python src/run_demo.py

It verifies included source/model hashes, recalculates the submitted eight-field health profile, checks the rounded score and simulated amount against the stored trace, exercises twenty authored routing contracts, predicts an original article topic and returns source-linked retrieval examples. It does not modify the database or call Azure. This is a compact package check; it does not claim to rerun the original 26-test suite or database restoration. Those actual executed records are preserved in Evaluation.json.

## Reproduce training

    python src/health_revision.py
    python src/pricing_demo.py
    python src/train_text.py
    python src/business_text.py

These scripts create the detailed generated outputs omitted from the delivery and overwrite local model/results files. Do not retrain merely to read the submitted outputs. The fixed seeds, grouped splits and raw source bytes reproduce the local experiment under the recorded dependency versions; arbitrary platform/version compatibility is not promised. The Azure model uses cloud/model_requirements.txt, separately from the local environment.

Health training uses all 253680 source rows with train/calibration/validation/test partitions. The original source and sample were explored earlier, so this is same-source iterative evaluation, not external clinical validation. The final random forest uses eight source-compatible inputs. Sigmoid calibration was evaluated but did not improve validation Brier score. New simulated quote thresholds come from validation score quantiles and are not actuarial prices. Text topics never diagnose a customer or alter a premium.

## Restore the database

Use an empty PostgreSQL 16 or later database, then run:

    psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f sql/database_snapshot.sql
    psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f sql/08_business_queries.sql

Set DATABASE_URL yourself. No credentials are embedded. The snapshot already contains schema and data; do not run other schema creation scripts on top. Historical lake-object metadata can refer to earlier Azure objects whose unused bytes are not duplicated in this compact package. PostgreSQL is not required for run_demo.py. Database installation and connection configuration depend on the user's operating system. The original 46-table deployment, eight rejection checks and snapshot restoration evidence are consolidated in Evaluation.json.

## Submission and stage boundary

Upload this single ZIP to the Part III Brightspace assignment. The Word report satisfies the report-format requirement; a duplicate PDF is intentionally omitted. The physical model includes both editable and viewing formats. The report covers physical design/optimization, business workflow, ML, data-lake linkage, Azure analysis, reference architecture and governance. Part IV implements authenticated UI, real review operations, accepted-quote events, topic approval and transactional issuance. No live customer website is claimed.
