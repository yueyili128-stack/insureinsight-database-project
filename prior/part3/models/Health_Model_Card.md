# Health model card

Version: p3-health-v2. Task: concurrent prediabetes or diabetes versus no diabetes in public CDC-derived data. Selected algorithm: eight_random_forest. Intended use: academic demonstration of versioned assessment and simulated quotations. No clinical, underwriting or actuarial approval is implied.

## Inputs and partitions

Inputs in order: BMI, PhysActivity, Smoker, Age, HighBP, HighChol, HeartDiseaseorAttack, GenHlth. Age is an ordinal source band; Smoker is lifetime 100-cigarette history; GenHlth is an ordered 1 through 5 self-report code. Booleans represent source indicators, not verified diagnoses. Missing values should prevent inference rather than become false. The database preserves older surveys with nullable additions but requires all eight values for v2 assessment. Sex, income and education are not predictors. No automatic causal or personalized explanation is provided.

All 253680 source rows are partitioned by identical baseline four-input profiles. Split counts: {"train": 125607, "calibration": 36264, "validation": 39434, "test": 52375}. Calibration fits only on its partition; selection uses validation; final test does not choose any revision setting. The source was explored previously, and the split_design entry in Evaluation.json documents historical row overlap. The study is not externally validated and does not establish patient independence.

## Evaluation and selection

The final forest has 160 trees, maximum depth 10 and minimum leaf size 40. The validation AUC selects it among the two eight-input candidates. Nested four/eight logistic fits at 5000, 20000 and full training size provide information and sample-size comparisons. Larger logistic sample sizes produce little AUC benefit. Sigmoid calibration does not improve validation Brier score; original scores are retained. The classifier threshold is 0.26. Both common-test comparators receive their own validation-selected threshold. AUC/AP/Brier do not depend on the classification threshold.

Current test AUC: 0.828835; average precision: 0.423234; Brier: 0.095621. Conditional 95% intervals use 200 paired profile-cluster bootstrap replicates. They exclude retraining/design-selection uncertainty. Detailed calibration, threshold and subgroup evidence is in consolidated results/Evaluation.json. Impurity feature importance can favor some predictors and is neither causal nor a reliable individual explanation.

## Quote compatibility

Model-specific simulated rule version: SIM-2026-H2. Boundaries: [0.123178, 0.283184]. They are selected from validation score quantiles .60/.85, rounded to six decimals, for scenario coverage only. Score precision and band checks are synchronized with PostgreSQL. The adjustments 0/10/20 percent remain fictional. New model scores must not silently reuse old rate bands. The historical model and earlier snapshot remain outside this compact submission in the separate development archive.

## Monitoring and Part IV

A future application must validate field meanings and ranges, retain timestamps and consent, show the version and limitations, require review, and monitor missingness and population shift. External prospective evaluation and clinical/actuarial review would be required before consequential use. Text topics do not establish health state or change price.
