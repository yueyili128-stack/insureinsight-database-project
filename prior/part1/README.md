# Insurance EDA Project Part I

28 entities | 200 attributes | 38 FK constraints | four case modules

## Open and review
- ER_Model.drawio: native editable model; open in diagrams.net with File > Open From > Device.
- ER_Model.pdf / ER_Model.png: complete diagram exports.
- Assignment_Report.docx: English report with entity catalog, rules, case verification, scope.
- Data_Dictionary.csv: all attributes, nullability, keys and rules.
- Relationships.csv: all FK groups and cardinalities.
- Case_Coverage.csv: 29 required design witnesses plus three health extension cases.
- Blueprint_Mapping.csv: retained, folded and deferred blueprint families.

## Scope
The four-case insurance core has 25 entities. Three Customer-module extensions support the health/lifestyle workflow: PatientHealthSurvey, ChronicDiseaseRecord and HealthAssessment. This version supersedes the earlier 25/26/33-entity alternatives for this direction. ServiceRequest is not included because the selected application is now the health-survey workflow.

Later stages must add actual unstructured sources and lineage; structured health-survey CSV files alone do not satisfy that requirement. No clinical accuracy, production deployment or insurance pricing validity is claimed.

## Rebuild
See Source/README.md. The archive name Li_p1_su26.zip follows the supplied Part I naming pattern for an individual submission. Add a teammate surname if applicable and check the report author details before submission.
