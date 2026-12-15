# Insurance application and quote use cases

## Actors and scope

A synthetic customer requests a quote; an authorized service user checks the application; a reviewer decides whether to approve, modify or reject the simulation. Part III implements batch analysis and database examples, not a deployed customer application.

## Request and assess

The customer selects ProductPlan, supplies a positive coverage amount and submits a dated survey. InsuranceApplication references the customer and product. Missing required model features prevent inference; an age band is never converted to exact age. Source-compatible eight-feature snapshots contain BMI, physical activity indicator, lifetime 100-cigarette indicator, age band, high blood pressure, high cholesterol, heart disease or attack history and general-health code. Older nullable surveys remain valid historical records, but health-v2 inference requires all eight values.

The health pipeline writes HealthAssessment with its survey and ModelVersion. A score is a concurrent classifier output, not an estimate of future disease or claim cost. Public research participants remain separate from operational customer identity. The twenty demo scenarios use public feature profiles with fictional customer assignments; this is scenario construction, not record linkage.

## Analyze supporting documents

LakeObject identifies an immutable file. DocumentAnalysis identifies its model and topic. The original two Part II documents receive educational routing labels. Public article topics cannot establish a customer's medical condition and never determine a price adjustment.

## Produce a quote

PricingRuleSet selects an immutable product-specific version effective on the quote date. PricingRule supplies a fictional score-band adjustment. Base premium equals the rule base multiplied by requested coverage divided by reference coverage. The quote stores the input snapshot, assessment, rule version and suggested amount. All twenty suggestions begin pending review.

## Review and issue

A reviewer records APPROVE with the unchanged suggested amount, MODIFY with a positive reviewed amount and explanation, or REJECT without an approved amount. The included approval row is a synthetic fixture. A reviewer correction creates a new quote revision, preserving the earlier quote and its review.

Part IV will implement authenticated reviewer identities, customer acceptance, expiry, payment preconditions and atomic creation of Contract, ContractBenefit and ContractPremium. The accepted product, customer, coverage and approved premium must match the issuance transaction. A rollback must leave no partial policy. No real quote is accepted and no policy is issued by this Part III prototype.

## State representation

Quote.status is an immutable creation snapshot, not a mutable workflow flag. QuoteCurrentState derives the initial review decision from QuoteReview. Subsequent acceptance and issuance require an append-only workflow event mechanism in Part IV; the presence of status literals alone does not enforce those transitions.
