-- =====================================================================
-- 02_star_schema.sql | Star-schema data warehouse for Power BI / analytics
-- Grain of fact_survey_response : ONE survey response (one student)
-- Built from the 3NF tables in 01_ddl_3nf.sql
-- =====================================================================
CREATE TABLE dim_date (date_key INTEGER PRIMARY KEY, full_date TEXT, year INTEGER, month INTEGER, month_name TEXT, day INTEGER, is_unknown INTEGER);
CREATE TABLE dim_gender        (gender_key INTEGER PRIMARY KEY, gender TEXT);
CREATE TABLE dim_study_year    (study_year_key INTEGER PRIMARY KEY, study_year TEXT, study_year_order INTEGER);
CREATE TABLE dim_origin        (origin_key INTEGER PRIMARY KEY, origin TEXT);
CREATE TABLE dim_funding_source(funding_source_key INTEGER PRIMARY KEY, funding_source TEXT);
CREATE TABLE dim_living        (living_key INTEGER PRIMARY KEY, living TEXT);
CREATE TABLE dim_transport     (transport_key INTEGER PRIMARY KEY, transport TEXT);
CREATE TABLE dim_study_style   (study_style_key INTEGER PRIMARY KEY, study_style TEXT);
CREATE TABLE dim_dropout_reason(reason_key INTEGER PRIMARY KEY, reason TEXT);
CREATE TABLE dim_risk_status   (risk_key INTEGER PRIMARY KEY, risk_label TEXT, dropout_risk INTEGER);

CREATE TABLE fact_survey_response (
  response_key INTEGER PRIMARY KEY,
  date_key INTEGER REFERENCES dim_date(date_key),
  gender_key INTEGER REFERENCES dim_gender(gender_key),
  study_year_key INTEGER REFERENCES dim_study_year(study_year_key),
  origin_key INTEGER REFERENCES dim_origin(origin_key),
  funding_source_key INTEGER REFERENCES dim_funding_source(funding_source_key),
  living_key INTEGER REFERENCES dim_living(living_key),
  transport_key INTEGER REFERENCES dim_transport(transport_key),
  study_style_key INTEGER REFERENCES dim_study_style(study_style_key),
  risk_key INTEGER REFERENCES dim_risk_status(risk_key),
  -- measures
  money_stress INTEGER, workload_stress INTEGER, family_duties INTEGER, family_support INTEGER, teacher_support INTEGER,
  completion_confidence INTEGER, attendance_code INTEGER, failed_courses_code INTEGER, grade_band_code INTEGER, study_hours_code INTEGER,
  work_hours_code INTEGER, dropout_thoughts_code INTEGER, dropout_risk INTEGER, stress_index REAL, support_index REAL
);
CREATE TABLE fact_dropout_reason (            -- bridge fact: one row per (response, reason cited)
  response_key INTEGER REFERENCES fact_survey_response(response_key),
  reason_key INTEGER REFERENCES dim_dropout_reason(reason_key),
  PRIMARY KEY (response_key, reason_key)
);

INSERT INTO dim_gender SELECT gender_id, gender_name FROM lk_gender;
INSERT INTO dim_study_year SELECT study_year_id, study_year_name, study_year_order FROM lk_study_year;
INSERT INTO dim_origin SELECT origin_id, origin_name FROM lk_origin;
INSERT INTO dim_funding_source SELECT funding_source_id, funding_source_name FROM lk_funding_source;
INSERT INTO dim_living SELECT living_id, living_name FROM lk_living;
INSERT INTO dim_transport SELECT transport_id, transport_name FROM lk_transport;
INSERT INTO dim_study_style SELECT study_style_id, study_style_name FROM lk_study_style;
INSERT INTO dim_dropout_reason SELECT reason_id, reason_name FROM lk_dropout_reason;
INSERT INTO dim_risk_status VALUES (0,'Not At Risk',0),(1,'At Risk',1);

-- date dimension: -1 = "Unknown" member for the 320 responses without a timestamp
INSERT INTO dim_date VALUES (-1,NULL,NULL,NULL,'Unknown',NULL,1);
INSERT INTO dim_date
SELECT DISTINCT CAST(strftime('%Y%m%d',response_ts) AS INTEGER), date(response_ts), CAST(strftime('%Y',response_ts) AS INTEGER),
       CAST(strftime('%m',response_ts) AS INTEGER), strftime('%Y-%m',response_ts), CAST(strftime('%d',response_ts) AS INTEGER), 0
FROM respondent WHERE response_ts IS NOT NULL;

INSERT INTO fact_survey_response
SELECT r.response_id, COALESCE(CAST(strftime('%Y%m%d',r.response_ts) AS INTEGER), -1),
       r.gender_id, r.study_year_id, r.origin_id, r.funding_source_id, r.living_id, r.transport_id, r.study_style_id, d.dropout_risk,
       w.money_stress, w.workload_stress, w.family_duties, w.family_support, w.teacher_support, w.completion_confidence,
       a.attendance_code, a.failed_courses_code, a.grade_band_code, a.study_hours_code, rw.work_hours_code,
       d.dropout_thoughts_code, d.dropout_risk,
       ROUND((w.money_stress+w.workload_stress+w.family_duties)/3.0,2), ROUND((w.family_support+w.teacher_support)/2.0,2)
FROM respondent r
JOIN wellbeing_score w USING(response_id) JOIN academic_behavior a USING(response_id)
JOIN resource_work rw USING(response_id) JOIN dropout_assessment d USING(response_id);

INSERT INTO fact_dropout_reason SELECT response_id, reason_id FROM response_reason;
