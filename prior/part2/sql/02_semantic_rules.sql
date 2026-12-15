-- Cross-table rules omitted by ordinary row CHECK constraints.
SET search_path TO insureinsight, public;

CREATE FUNCTION check_survey_person() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NOT EXISTS (SELECT 1 FROM "Customer" WHERE id=NEW.customer_id AND party_type='PERSON') THEN
  RAISE EXCEPTION 'Health surveys require a PERSON customer';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER trg_survey_person BEFORE INSERT OR UPDATE ON "PatientHealthSurvey"
 FOR EACH ROW EXECUTE FUNCTION check_survey_person();

CREATE FUNCTION check_license_authorization() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE a BIGINT; b BIGINT; start_on DATE; end_on DATE;
BEGIN
 SELECT associate_id,issue_date,expiry_date INTO a,start_on,end_on FROM "License" WHERE id=NEW.license_id;
 SELECT associate_id INTO b FROM "WritingNumber" WHERE id=NEW.writing_number_id;
 IF a IS DISTINCT FROM b OR a IS NULL THEN RAISE EXCEPTION 'License and writing number must have the same Associate'; END IF;
 IF NEW.effective_start < start_on OR NEW.effective_start > end_on OR NEW.effective_end IS NULL OR NEW.effective_end > end_on + 1 THEN
  RAISE EXCEPTION 'Authorization must have a bounded interval within legal validity';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER trg_license_authorization BEFORE INSERT OR UPDATE ON "LicenseWritingNumber"
 FOR EACH ROW EXECUTE FUNCTION check_license_authorization();

CREATE FUNCTION check_benefit_plan() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE a BIGINT; b BIGINT;
BEGIN
 IF NEW.rider_id IS NOT NULL THEN
  SELECT plan_id INTO a FROM "Contract" WHERE id=NEW.contract_id;
  SELECT plan_id INTO b FROM "ProductRider" WHERE id=NEW.rider_id;
  IF a IS DISTINCT FROM b THEN RAISE EXCEPTION 'Rider must belong to the contract plan'; END IF;
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER trg_benefit_plan BEFORE INSERT OR UPDATE ON "ContractBenefit"
 FOR EACH ROW EXECUTE FUNCTION check_benefit_plan();

CREATE FUNCTION check_origin_membership() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE a TEXT; b BIGINT;
BEGIN
 IF NEW.origin_membership_id IS NOT NULL THEN
  SELECT account_company_code,account_id INTO a,b FROM "AccountMember" WHERE id=NEW.origin_membership_id;
  IF a IS DISTINCT FROM NEW.company_code OR b IS DISTINCT FROM NEW.account_id THEN
   RAISE EXCEPTION 'Origin membership must reference the same employer account';
  END IF;
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER trg_origin_membership BEFORE INSERT OR UPDATE ON "Contract"
 FOR EACH ROW EXECUTE FUNCTION check_origin_membership();

-- Referenced identity/ownership facts are stable; use a new version to change them.
CREATE FUNCTION reject_party_type_change() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.party_type IS DISTINCT FROM OLD.party_type THEN RAISE EXCEPTION 'Customer party type is immutable'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER trg_party_type_immutable BEFORE UPDATE ON "Customer"
 FOR EACH ROW EXECUTE FUNCTION reject_party_type_change();

CREATE FUNCTION check_ready_assessment() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NOT EXISTS (SELECT 1 FROM "ModelVersion" WHERE id=NEW.model_version_id AND status='READY') THEN
  RAISE EXCEPTION 'Assessment requires a READY model version';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER trg_ready_assessment BEFORE INSERT OR UPDATE ON "HealthAssessment"
 FOR EACH ROW EXECUTE FUNCTION check_ready_assessment();

-- Physical-stage obligations: reject multi-row hierarchy cycles; serialize overlapping
-- temporal changes; revalidate child authorizations when legal dates change; enforce
-- share totals and active-contract role participation in business transactions.
-- These are explicitly documented and are not misrepresented as ordinary CHECKs.
