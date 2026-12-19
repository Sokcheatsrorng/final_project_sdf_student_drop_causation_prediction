-- =====================================================================
-- 01_ddl_3nf.sql  |  Normalised (3NF) schema – student dropout survey
-- Engine: SQLite (ANSI SQL; works in PostgreSQL/MySQL with minor type edits)
-- Source: staging table stg_survey  (= data/cleaned/cleaned_survey.csv)
-- 3NF rule applied: every non-key attribute depends on the key, the whole key and nothing but the key.
--   * repeated text categories moved to lookup tables
--   * multi-valued 'dropout_reason' moved to a many-to-many bridge table
--   * derived columns (stress_index, risk_label...) are NOT stored – they are computed in views
-- =====================================================================
PRAGMA foreign_keys = ON;

-- ---------- lookup tables ----------
CREATE TABLE lk_gender        (gender_id INTEGER PRIMARY KEY, gender_name TEXT NOT NULL UNIQUE);
CREATE TABLE lk_study_year    (study_year_id INTEGER PRIMARY KEY, study_year_name TEXT NOT NULL UNIQUE, study_year_order INTEGER NOT NULL);
CREATE TABLE lk_origin        (origin_id INTEGER PRIMARY KEY, origin_name TEXT NOT NULL UNIQUE);
CREATE TABLE lk_study_style   (study_style_id INTEGER PRIMARY KEY, study_style_name TEXT NOT NULL UNIQUE);
CREATE TABLE lk_funding_source(funding_source_id INTEGER PRIMARY KEY, funding_source_name TEXT NOT NULL UNIQUE);
CREATE TABLE lk_living        (living_id INTEGER PRIMARY KEY, living_name TEXT NOT NULL UNIQUE);
CREATE TABLE lk_transport     (transport_id INTEGER PRIMARY KEY, transport_name TEXT NOT NULL UNIQUE);
CREATE TABLE lk_dropout_reason(reason_id INTEGER PRIMARY KEY, reason_name TEXT NOT NULL UNIQUE);

-- ---------- core entity: one survey respondent ----------
CREATE TABLE respondent (
  response_id          INTEGER PRIMARY KEY,
  response_ts          TEXT,                       -- NULL when the form export had no timestamp (320 rows)
  gender_id            INTEGER NOT NULL REFERENCES lk_gender(gender_id),
  study_year_id        INTEGER NOT NULL REFERENCES lk_study_year(study_year_id),
  origin_id            INTEGER NOT NULL REFERENCES lk_origin(origin_id),
  study_style_id       INTEGER NOT NULL REFERENCES lk_study_style(study_style_id),
  funding_source_id    INTEGER NOT NULL REFERENCES lk_funding_source(funding_source_id),
  living_id            INTEGER NOT NULL REFERENCES lk_living(living_id),
  transport_id         INTEGER NOT NULL REFERENCES lk_transport(transport_id),
  age_range_code       INTEGER CHECK (age_range_code BETWEEN 1 AND 4),
  parent_education_code INTEGER CHECK (parent_education_code BETWEEN 1 AND 4),
  parent_education_imputed INTEGER NOT NULL DEFAULT 0 CHECK (parent_education_imputed IN (0,1))
);

-- ---------- 1:1 detail tables ----------
CREATE TABLE wellbeing_score (
  response_id INTEGER PRIMARY KEY REFERENCES respondent(response_id),
  money_stress INTEGER CHECK (money_stress BETWEEN 1 AND 5),
  workload_stress INTEGER CHECK (workload_stress BETWEEN 1 AND 5),
  family_duties INTEGER CHECK (family_duties BETWEEN 1 AND 5),
  family_support INTEGER CHECK (family_support BETWEEN 1 AND 5),
  teacher_support INTEGER CHECK (teacher_support BETWEEN 1 AND 5),
  completion_confidence INTEGER CHECK (completion_confidence BETWEEN 1 AND 5)
);
CREATE TABLE academic_behavior (
  response_id INTEGER PRIMARY KEY REFERENCES respondent(response_id),
  study_hours_code INTEGER, attendance_code INTEGER, late_submission_code INTEGER,
  grade_band_code INTEGER, failed_courses_code INTEGER, sleep_hours_code INTEGER
);
CREATE TABLE resource_work (
  response_id INTEGER PRIMARY KEY REFERENCES respondent(response_id),
  own_computer_code INTEGER, home_internet_code INTEGER, screen_hours_code INTEGER,
  work_hours_code INTEGER, commute_min_code INTEGER, commute_min_imputed INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE dropout_assessment (
  response_id INTEGER PRIMARY KEY REFERENCES respondent(response_id),
  dropout_thoughts_code INTEGER NOT NULL CHECK (dropout_thoughts_code BETWEEN 1 AND 4),
  dropout_risk INTEGER NOT NULL CHECK (dropout_risk IN (0,1)),
  reason_not_answered INTEGER NOT NULL DEFAULT 0,
  contradiction_flag INTEGER NOT NULL DEFAULT 0
);

-- ---------- many-to-many: respondent <-> reason (replaces the multi-valued text column) ----------
CREATE TABLE response_reason (
  response_id INTEGER NOT NULL REFERENCES respondent(response_id),
  reason_id   INTEGER NOT NULL REFERENCES lk_dropout_reason(reason_id),
  PRIMARY KEY (response_id, reason_id)
);

-- ---------- derived values live in a view, not in tables (3NF) ----------
CREATE VIEW v_response_flat AS
SELECT r.response_id, r.response_ts, g.gender_name, sy.study_year_name, sy.study_year_order, o.origin_name,
       ss.study_style_name, f.funding_source_name, l.living_name, t.transport_name,
       w.money_stress, w.workload_stress, w.family_duties, w.family_support, w.teacher_support, w.completion_confidence,
       ROUND((w.money_stress + w.workload_stress + w.family_duties)/3.0, 2) AS stress_index,
       ROUND((w.family_support + w.teacher_support)/2.0, 2)                 AS support_index,
       a.attendance_code, a.failed_courses_code, a.grade_band_code, a.study_hours_code,
       d.dropout_thoughts_code, d.dropout_risk
FROM respondent r
JOIN lk_gender g ON g.gender_id=r.gender_id
JOIN lk_study_year sy ON sy.study_year_id=r.study_year_id
JOIN lk_origin o ON o.origin_id=r.origin_id
JOIN lk_study_style ss ON ss.study_style_id=r.study_style_id
JOIN lk_funding_source f ON f.funding_source_id=r.funding_source_id
JOIN lk_living l ON l.living_id=r.living_id
JOIN lk_transport t ON t.transport_id=r.transport_id
JOIN wellbeing_score w ON w.response_id=r.response_id
JOIN academic_behavior a ON a.response_id=r.response_id
JOIN dropout_assessment d ON d.response_id=r.response_id;

-- ---------- populate (from stg_survey) ----------
INSERT INTO lk_gender(gender_name)         SELECT DISTINCT gender FROM stg_survey ORDER BY 1;
INSERT INTO lk_study_year(study_year_name, study_year_order) SELECT DISTINCT study_year, study_year_order FROM stg_survey ORDER BY 2;
INSERT INTO lk_origin(origin_name)         SELECT DISTINCT origin FROM stg_survey ORDER BY 1;
INSERT INTO lk_study_style(study_style_name) SELECT DISTINCT study_style FROM stg_survey ORDER BY 1;
INSERT INTO lk_funding_source(funding_source_name) SELECT DISTINCT funding_source FROM stg_survey ORDER BY 1;
INSERT INTO lk_living(living_name)         SELECT DISTINCT living FROM stg_survey ORDER BY 1;
INSERT INTO lk_transport(transport_name)   SELECT DISTINCT transport FROM stg_survey ORDER BY 1;
INSERT INTO lk_dropout_reason(reason_name) VALUES ('Money'),('Work'),('Family'),('Courses too difficult'),('Low motivation'),('Health'),('Other');

INSERT INTO respondent
SELECT s.response_id, s.timestamp, g.gender_id, sy.study_year_id, o.origin_id, ss.study_style_id, f.funding_source_id, l.living_id, t.transport_id,
       s.age_range_code, s.parent_education_code, s.parent_education_code_imputed
FROM stg_survey s
JOIN lk_gender g ON g.gender_name=s.gender JOIN lk_study_year sy ON sy.study_year_name=s.study_year
JOIN lk_origin o ON o.origin_name=s.origin JOIN lk_study_style ss ON ss.study_style_name=s.study_style
JOIN lk_funding_source f ON f.funding_source_name=s.funding_source JOIN lk_living l ON l.living_name=s.living
JOIN lk_transport t ON t.transport_name=s.transport;

INSERT INTO wellbeing_score SELECT response_id, money_stress, workload_stress, family_duties, family_support, teacher_support, completion_confidence FROM stg_survey;
INSERT INTO academic_behavior SELECT response_id, study_hours_code, attendance_code, late_submission_code, grade_band_code, failed_courses_code, sleep_hours_code FROM stg_survey;
INSERT INTO resource_work SELECT response_id, own_computer_code, home_internet_code, screen_hours_code, work_hours_code, commute_min_code, commute_min_code_imputed FROM stg_survey;
INSERT INTO dropout_assessment SELECT response_id, dropout_thoughts_code, dropout_risk, reason_not_answered, contradiction_flag FROM stg_survey;

INSERT INTO response_reason SELECT response_id,1 FROM stg_survey WHERE reason_money=1 UNION ALL
SELECT response_id,2 FROM stg_survey WHERE reason_work=1 UNION ALL
SELECT response_id,3 FROM stg_survey WHERE reason_family=1 UNION ALL
SELECT response_id,4 FROM stg_survey WHERE reason_courses_too_difficult=1 UNION ALL
SELECT response_id,5 FROM stg_survey WHERE reason_low_motivation=1 UNION ALL
SELECT response_id,6 FROM stg_survey WHERE reason_health=1 UNION ALL
SELECT response_id,7 FROM stg_survey WHERE reason_other=1;
