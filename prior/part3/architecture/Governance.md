# Reference architecture and governance

## Foundational principles and delivery method

Separate evidence from decisions; keep immutable source, model and rule lineage; validate inputs before analysis; use the smallest appropriate deployment; and require human review of simulation outcomes. Organize the solution into business, application, DIKW and infrastructure domains. The delivery method is scope and data-rights review, source registration, quality checks, model evaluation, database measurement, bounded deployment and operational monitoring. Each promotion requires recorded evidence and an accountable owner.

## Business and application

The prototype supports insurance customer health screening, educational document routing and a fictional premium suggestion for human review. Operational ownership covers account, associate, contract and customer domains. The Python batch layer performs preparation, inference and auditable writes. A future application authenticates customers and reviewers and executes acceptance and issuance transactions.

## DIKW

Data consists of public surveys, research abstracts and NIH articles. Information consists of validated fields, document labels, source registrations and queryable joins. Knowledge consists of held-out model evidence and error patterns. Wisdom is a human decision about whether the evidence is sufficient; a classifier does not authorize underwriting or a rate change.

## Infrastructure and scalability

PostgreSQL stores operational relations and analytical lineage. Azure Blob stores immutable objects; Azure Machine Learning runs a bounded batch text job. Small-scale local model selection is kept separate from independent cloud retraining. Scale through versioned object partitions, incremental ingestion manifests and bounded parallel batch inference. Stream processing is not warranted by the collected static data. No TB-scale throughput is claimed.

## Quality and lifecycle

Check hashes, schemas and required model features before registration. Retain raw objects and deterministic split manifests. Quarantine invalid arrivals rather than silently repairing labels. Exclude ambiguous multi-label abstracts only to define this single-label experiment, recording the excluded counts. Exact feature-profile groups stay in one health partition. Near-duplicate abstracts and research population shift remain limitations.

## Access and accountability

Use private containers, Microsoft Entra authentication and container-scoped permissions. Keep credentials out of code and output files. The Azure workspace identity accesses only its associated new resources. Do not expand the earlier account's container role. Restrict actual personal health intake to a future consented workflow with retention and deletion rules. Public academic data is not proof that patient records may be collected.

## Bias and transparency

The health source population and class prevalence constrain generalization. Sex is excluded from health inputs, but age band is included; excluding one attribute does not establish fairness. Report subgroup counts and error rates without declaring parity. Pricing bands and multipliers are explicitly fictional, not learned or legally validated underwriting rules. A production pricing project requires appropriate actuarial data, policy review and validation before deployment.

## Operations

Keep model, feature, split, rule and quote revisions. Freeze approved historical evidence. Monitor failed jobs, unexpected class distributions and inference missingness. Refresh the analytical materialized view after a completed batch; never use a stale portfolio view to issue a quote. Future retraining requires separate evaluation and reviewer approval before promotion. Database backups and cloud recovery must be tested in a durable deployment; this temporary execution environment is not a production host.
