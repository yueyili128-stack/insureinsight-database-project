SET search_path TO insureinsight, public;

-- Operational survey -> registered unstructured document -> original publisher.
SELECT c.id AS customer_id, c.display_name, s.id AS survey_id,
       l.object_key, l.mime_type, l.sha256, d.publisher, d.source_url,
       sd.document_role
FROM "Customer" c
JOIN "PatientHealthSurvey" s ON s.customer_id=c.id
JOIN "SurveyDocument" sd ON sd.survey_id=s.id
JOIN "LakeObject" l ON l.id=sd.object_id
JOIN "DataSource" d ON d.id=l.source_id
WHERE c.id=1;

-- Product knowledge is M:N and is not a customer diagnosis.
SELECT p.plan_name,l.object_key,d.source_url
FROM "ProductPlan" p JOIN "PlanDocument" pd ON pd.plan_id=p.id
JOIN "LakeObject" l ON l.id=pd.object_id
JOIN "DataSource" d ON d.id=l.source_id;

-- Dataset isolation: different targets remain separately versioned.
SELECT o.target_scheme, count(*) AS available_rows
FROM "ExternalObservation" o GROUP BY o.target_scheme;

-- A later inference output joins to immutable input and model lineage.
-- Returns no rows in Part II because no model has been trained.
SELECT a.id,s.customer_id,m.model_name,m.version_tag,m.target_definition,
       a.probability,a.risk_tier,a.assessed_at
FROM "HealthAssessment" a
JOIN "PatientHealthSurvey" s ON s.id=a.survey_id
JOIN "ModelVersion" m ON m.id=a.model_version_id;
