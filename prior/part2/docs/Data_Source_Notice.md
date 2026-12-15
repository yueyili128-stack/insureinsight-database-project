# Data source and transformation notice

The data files are independent public research and knowledge sources. They are not operational insurance customer records.

## CDC derived indicators
UCI Machine Learning Repository, CDC Diabetes Health Indicators, DOI 10.24432/C53919.
https://archive.ics.uci.edu/dataset/891/cdc+diabetes+health+indicators
Raw bytes are the UCI-hosted binary-label data.csv distribution. The curated CSV is a fixed-seed 5,000-row sample with original CSV line numbers. The original linked Kaggle distribution declares CC0 Public Domain, verified in metadata/original_dataset_license.json. Preserve the original provenance for reuse. Do not assume the broad three-class description describes this binary file.

## Early stage diabetes questionnaire
UCI Machine Learning Repository, Early Stage Diabetes Risk Prediction, DOI 10.24432/C5VG8H, 2020, CC BY 4.0.
https://archive.ics.uci.edu/dataset/529/early+stage+diabetes+risk+prediction+dataset
Associated study: M. M. F. Islam, Rahatara Ferdousi, Sadikur Rahman and Humayra Yasmin Bushra, Likelihood Prediction of Diabetes at Early Stage Using Data Mining Techniques, 2019.
License: https://creativecommons.org/licenses/by/4.0/
Changes: CSV headers normalized to lowercase with underscores; whitespace trimmed; source_row added. Labels remain Positive/Negative. No source record is deleted or relabeled.

## Unstructured knowledge documents
NIDDK / NIH, Risk Factors for Type 2 Diabetes and Preventing Type 2 Diabetes.
Exact URLs, retrieval times and checksums are in data_lake/metadata/source_manifest.json.
Original HTML and extracted text are retained for education and source traceability. Third-party images are not reproduced as report illustrations. Extracted text can include navigation/footer text; it is a derivative for review, not a curated patient-note training corpus.

