# Data sources and scope

The CDC-derived diabetes health indicators are UCI dataset 891, DOI 10.24432/C53919, downloaded from https://archive.ics.uci.edu/static/public/891/data.csv . The original distribution license record in the full project identifies CC0. The source has 253680 rows; the 5000-row Part II derivative is retained only for historical-overlap accounting in the revised split, not as a second training population.

Medical Abstracts Text Classification is by Tim Schopf, Daniel Braun and Florian Matthes, DOI 10.1145/3582768.3582795, distributed at https://huggingface.co/datasets/TimSchopf/medical_abstracts . The included original dataset README and Sources.json retain the CC BY-SA 3.0 attribution, fixed revision and hashes. Filtered text and predictions are derived from that corpus and retain its attribution and sharing conditions.

The two original public NIH NIDDK texts derive from https://www.niddk.nih.gov/health-information/diabetes/overview/risk-factors-type-2-diabetes and https://www.niddk.nih.gov/health-information/diabetes/overview/preventing-type-2-diabetes . They are Part II snapshots for educational document analysis, not patient evidence. No third-party images are reused.

business_documents.json includes ten explicitly synthetic project-authored snippets and copies of the two original articles. business_routing_cases.json contains twenty authored contract fixtures, not independent accuracy data. Historical early-stage questionnaire data is not used by the final models and is omitted from this submission copy. Full source metadata and earlier snapshots remain in the separately retained development archive. Sources.json records hashes of the inputs and executable models actually included here.
