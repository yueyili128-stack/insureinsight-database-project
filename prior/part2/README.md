# InsureInsight Part II

Individual project by Yueyi Li. PostgreSQL logical schema and an actual small hybrid data lake.

## Current status
- Logical schema: 40 tables, 265 columns, 58 FKs and 48 row CHECK constraints.
- Actual collection: 253,680 original CDC-derived rows, a fixed 5,000-row sample, 520 early-stage questionnaire rows, and two real HTML documents with text derivatives.
- Engine validation: PASS; 5,520 research observations, 10 object registrations, zero predictions.
- Azure deployment: VERIFIED. See evidence/cloud_deployment.json and cloud/Deployment_Notes.md for the completed deployment; cloud/Azure_Steps.md describes an optional local rerun.

## Contents
- Li_Part2_Report.docx: black text, no tables, individual-project wording.
- model/: editable logical model, PDF/PNG, dictionary, 28-entity mapping and optimization register, architecture and lake flow.
- sql/: schema, cross-table rules, demonstration and real-source registration load, hybrid queries.
- data_lake/: original public data bytes, curated derivatives, metadata and provenance.
- scripts/: reproducible builders and PostgreSQL engine validation.
- cloud/: private-container upload and checksum verifier.
- evidence/: actual machine-readable validation, sample join and deployment status.

## PostgreSQL execution
Run these in order against an empty insureinsight schema in PostgreSQL 16 or later:
1. sql/01_logical_schema.sql
2. sql/02_semantic_rules.sql
3. sql/03_demo_and_source_data.sql
4. sql/04_hybrid_queries.sql

No script drops or overwrites an existing schema. Use a new database/schema for a rerun.
The demonstration operational customers are synthetic. Research rows never impersonate Customer records. No models or assessments are invented.

## Reproduce
Install requirements.txt. From the extracted project directory:
1. python scripts/collect_data.py
2. python scripts/build_model.py
3. python scripts/build_seed.py
4. python scripts/render_model.py
5. python scripts/build_diagrams.py
6. node scripts/validate_postgres.mjs (install @electric-sql/pglite@0.5.16 in this directory first)
7. python scripts/build_report.py
8. python scripts/package.py

Graphviz is required for architecture renders. Python source collection uses standard libraries. The authoritative Part I schema is model/part1_model.json; Part II is model/logical_model.json.

## Data provenance
UCI 891 DOI 10.24432/C53919; UCI 529 DOI 10.24432/C5VG8H (CC BY 4.0); NIDDK/NIH risk-factor and prevention documents. Consult data_lake/metadata/source_manifest.json for URLs and rights statements. Positive labels across the two datasets have different meanings and are not pooled automatically. UCI 891 positive means prediabetes OR diabetes, not confirmed type 2 disease or future onset.
