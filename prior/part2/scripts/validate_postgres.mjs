// PostgreSQL engine validation using PGlite; no cloud database claim is made.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const {PGlite}=await import(process.env.PGLITE_MODULE_URL || '@electric-sql/pglite');
const db=new PGlite();
let results=[];
for(const file of ['01_logical_schema.sql','02_semantic_rules.sql','03_demo_and_source_data.sql']){
 await db.exec(fs.readFileSync(path.join(root,'sql',file),'utf8'));
 results.push({check:'Execute '+file,result:'PASS'});
}
async function reject(name,sql){
 try{await db.exec(sql);throw new Error('Unexpected success: '+name)}
 catch(e){if(e.message.startsWith('Unexpected success'))throw e;results.push({check:name,result:'PASS',rejected_with:e.message.split('\n')[0]});}
}
await reject('Normalized same-company duplicate',`INSERT INTO "Account" (company_code,account_name,postal_address,status) VALUES ('COL','  DEMO   EMPLOYER  ','100 Example Street','ACTIVE')`);
await reject('Composite account identity',`INSERT INTO "AccountMember" (account_company_code,account_id,customer_id,employment_role,effective_start) VALUES ('NY',999,1,'EMPLOYEE','2026-01-01')`);
await reject('Unknown disease status is explicit',`INSERT INTO "ChronicDiseaseRecord" (customer_id,observed_on,condition_code,condition_status,source_reference) VALUES (1,'2026-11-16','DIABETES','HEALTHY_BY_OMISSION','demo')`);
await reject('Trust cannot submit a survey',`INSERT INTO "PatientHealthSurvey" (customer_id,surveyed_at,sex_at_survey,smoking_status,alcohol_level,diet_quality,stress_level) VALUES (21,now(),'UNKNOWN','UNKNOWN','UNKNOWN','UNKNOWN','UNKNOWN')`);
await reject('Age band cannot become exact age',`UPDATE "PatientHealthSurvey" SET age_band_code=5 WHERE id=1`);
await reject('Authorization cannot cross associates',`INSERT INTO "LicenseWritingNumber" (license_id,writing_number_id,effective_start,effective_end) VALUES (1,2,'2026-01-01','2027-01-01')`);
await reject('Reversed temporal interval',`INSERT INTO "AccountMember" (account_company_code,account_id,customer_id,employment_role,effective_start,effective_end) VALUES ('COL',1,1,'EMPLOYEE','2026-01-02','2026-01-01')`);
await reject('Orphan observation object',`INSERT INTO "ExternalObservation" (object_id,source_row,target_scheme,label_raw,features) VALUES (99999,2,'EARLY_DIABETES_CLASS','Positive','{}')`);
await reject('Duplicate object source row',`INSERT INTO "ExternalObservation" (object_id,source_row,target_scheme,label_raw,features) SELECT object_id,source_row,target_scheme,label_raw,features FROM "ExternalObservation" LIMIT 1`);
const counts=(await db.query(`SELECT (SELECT count(*) FROM information_schema.tables WHERE table_schema='insureinsight' AND table_type='BASE TABLE')::int AS tables,(SELECT count(*) FROM "ExternalObservation")::int AS research_rows,(SELECT count(*) FROM "LakeObject")::int AS lake_objects,(SELECT count(*) FROM "HealthAssessment")::int AS predictions`)).rows[0];
if(counts.tables!==40 || counts.research_rows!==5520 || counts.lake_objects!==10 || counts.predictions!==0)throw Error(JSON.stringify(counts));
const joined=(await db.query(`SELECT c.display_name,s.id AS survey_id,l.object_key,d.source_key,sd.document_role FROM "Customer" c JOIN "PatientHealthSurvey" s ON s.customer_id=c.id JOIN "SurveyDocument" sd ON sd.survey_id=s.id JOIN "LakeObject" l ON l.id=sd.object_id JOIN "DataSource" d ON d.id=l.source_id WHERE c.id=1`)).rows;
if(joined.length!==1)throw Error('Hybrid linkage query failed');
fs.writeFileSync(path.join(root,'evidence','hybrid_join_result.json'),JSON.stringify(joined,null,2));
fs.writeFileSync(path.join(root,'evidence','postgres_validation.json'),JSON.stringify({engine:'PGlite PostgreSQL WASM',engine_version:(await db.query('SELECT version()')).rows[0],status:'PASS',counts,checks:results,cloud_database_deployed:false},null,2));
await db.close();
console.log(JSON.stringify({status:'PASS',counts,checks:results.length,hybrid_join_rows:joined.length}));
