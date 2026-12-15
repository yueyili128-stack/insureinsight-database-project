# InsureInsight — NYU Database Systems Final Project

Individual project by Yueyi Li, Fall 2026.

## Download and run

Download **[Li_final-project_fa26.zip](Li_final-project_fa26.zip)** and extract it. Open the extracted **InsureInsight** folder. It contains the complete application source, SQL migration, trained models, public data, tests, screenshots, architecture diagrams, and retained final Parts I–III artifacts. The README inside that folder provides Linux and Windows/PostgreSQL setup instructions.

The project is packaged as one archive to keep the submission and GitHub copy identical. Downloading this repository's ZIP adds an outer folder: extract Li_final-project_fa26.zip inside it to reach the executable source.

Read **[Li_Part4_Report.docx](Li_Part4_Report.docx)** for the final report.

## Implemented workflows

- Eight-input health assessment → simulated quote → reviewer approval/modification → customer acceptance → atomic policy issuance.
- Public/synthetic text intake → versioned analysis in PostgreSQL → human verification → approved retrieval → automatic candidate retraining → validation → administrator deployment or rollback.
- SQLAlchemy ORM, role/ownership checks, durable jobs, artifact hashes, append-only audit and transactional failure handling.

## Verification

23 PostgreSQL integration tests passed. Ten actual interface screenshots and the successful end-to-end execution record are included. A 50-row local benchmark reduced SELECT statements from 203 to 2; the scope and measurements are documented in the report and JSON evidence.

## Scope and provenance

This is a local academic demonstration, not a hosted insurance service. Health scores estimate the public source dataset's concurrent diabetes-status target; prices are fictional rules, not actuarial recommendations. Text topics never change a customer health score or premium. Only public or synthetic data is used. Original dataset attribution, licenses, hashes and model limitations are retained inside the archive.

Archive SHA-256: `dec5f2c0f37f32246405f7b0ee9540e7adb1a83a6046d5b657aab376f66cb9e7`.
