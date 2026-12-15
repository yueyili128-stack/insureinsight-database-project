SET search_path TO insureinsight,public;
-- Recent versioned quotes for one application, using the indexed access pattern.
SELECT id,suggested_premium FROM "Quote" WHERE application_id=1 ORDER BY created_at DESC LIMIT 10;
-- Trace the quote back to its input, model and product.
SELECT q.id,c.display_name,p.plan_name,s.surveyed_at,h.probability,h.risk_tier,
       v.version_tag AS model_version,rs.version_tag AS rule_version,
       q.base_premium,q.adjustment,q.suggested_premium,r.decision,r.approved_premium
FROM "Quote" q
JOIN "InsuranceApplication" a ON a.id=q.application_id
JOIN "Customer" c ON c.id=a.customer_id
JOIN "ProductPlan" p ON p.id=a.plan_id
JOIN "HealthAssessment" h ON h.id=q.assessment_id
JOIN "PatientHealthSurvey" s ON s.id=h.survey_id
JOIN "ModelVersion" v ON v.id=h.model_version_id
JOIN "PricingRuleSet" rs ON rs.id=q.rule_set_id
LEFT JOIN "QuoteReview" r ON r.quote_id=q.id
ORDER BY q.id;
-- Topic classification of the original narrative objects, not patient diagnosis.
SELECT o.object_key,d.topic_label,d.usage,m.version_tag
FROM "DocumentAnalysis" d JOIN "LakeObject" o ON o.id=d.object_id
JOIN "ModelVersion" m ON m.id=d.model_version_id;
-- Refresh after a completed analysis batch; not used for transactional pricing.
REFRESH MATERIALIZED VIEW "QuotePortfolioSnapshot";
SELECT * FROM "QuotePortfolioSnapshot";
