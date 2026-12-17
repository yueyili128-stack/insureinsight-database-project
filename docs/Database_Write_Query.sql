-- Bind :quote_id to the generated quote ID from Database_Write_Evidence.json.
SELECT c.id AS customer_id, a.id AS application_id,
       h.id AS assessment_id, q.id AS quote_id,
       k.id AS contract_id, h.probability AS health_score,
       a.coverage_amount AS coverage_usd,
       q.suggested_premium AS original_monthly_usd,
       r.approved_premium AS reviewed_monthly_usd,
       p.annualized_premium AS annual_premium_usd,
       k.status AS policy_status
FROM insureinsight."Quote" q
JOIN insureinsight."InsuranceApplication" a ON a.id=q.application_id
JOIN insureinsight."Customer" c ON c.id=a.customer_id
JOIN insureinsight."HealthAssessment" h ON h.id=q.assessment_id
JOIN insureinsight."QuoteReview" r ON r.quote_id=q.id
JOIN insureinsight."ApplicationEvent" e
  ON e.quote_id=q.id AND e.event_type='ISSUED'
JOIN insureinsight."Contract" k ON k.id=e.contract_id
JOIN insureinsight."ContractBenefit" b ON b.contract_id=k.id
JOIN insureinsight."ContractPremium" p ON p.benefit_id=b.id
WHERE q.id=:quote_id;
