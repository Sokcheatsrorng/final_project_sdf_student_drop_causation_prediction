-- =====================================================================
-- 03_window_functions.sql | RANK, DENSE_RANK, LAG, LEAD, NTILE on the star schema
-- NOTE on time: only 55 of 375 responses carry a timestamp (29 Nov - 2 Dec 2026), so true MoM/YoY
-- cannot be measured. Q3 uses STUDY YEAR as the ordered period (Year n vs Year n-1 = "cohort YoY").
-- Q4 shows the MoM / YoY pattern on the date dimension so it works unchanged when real dates exist.
-- =====================================================================

-- Q1. RANK vs DENSE_RANK: which funding sources carry the highest dropout risk?
SELECT funding_source, n, at_risk, ROUND(100.0*at_risk/n,1) AS risk_pct,
       RANK()       OVER (ORDER BY 1.0*at_risk/n DESC) AS risk_rank,
       DENSE_RANK() OVER (ORDER BY ROUND(1.0*at_risk/n,1) DESC) AS risk_dense_rank_10pct_bands
FROM (SELECT d.funding_source, COUNT(*) n, SUM(f.dropout_risk) at_risk
      FROM fact_survey_response f JOIN dim_funding_source d USING(funding_source_key)
      WHERE d.funding_source <> 'Unknown' GROUP BY d.funding_source)
ORDER BY risk_rank;

-- Q2. Rank the reasons students cite (among those who gave a reason)
SELECT reason, cited, ROUND(100.0*cited/SUM(cited) OVER (),1) AS share_pct,
       RANK() OVER (ORDER BY cited DESC) AS reason_rank,
       SUM(cited) OVER (ORDER BY cited DESC ROWS UNBOUNDED PRECEDING) AS running_total
FROM (SELECT d.reason, COUNT(*) cited FROM fact_dropout_reason b JOIN dim_dropout_reason d USING(reason_key) GROUP BY d.reason)
ORDER BY reason_rank;

-- Q3. LAG / LEAD: study-year-over-study-year change in dropout risk (cohort "YoY")
WITH by_year AS (
  SELECT s.study_year, s.study_year_order, COUNT(*) n, ROUND(100.0*AVG(f.dropout_risk),1) risk_pct, ROUND(AVG(f.stress_index),2) avg_stress
  FROM fact_survey_response f JOIN dim_study_year s USING(study_year_key)
  WHERE s.study_year_order BETWEEN 1 AND 4 GROUP BY s.study_year, s.study_year_order)
SELECT study_year, n, risk_pct,
       LAG(risk_pct)  OVER (ORDER BY study_year_order) AS prev_year_risk_pct,
       ROUND(risk_pct - LAG(risk_pct) OVER (ORDER BY study_year_order),1) AS yoy_change_pts,
       LEAD(risk_pct) OVER (ORDER BY study_year_order) AS next_year_risk_pct,
       avg_stress,
       ROUND(avg_stress - LAG(avg_stress) OVER (ORDER BY study_year_order),2) AS stress_change,
       DENSE_RANK() OVER (ORDER BY risk_pct DESC) AS risk_rank
FROM by_year ORDER BY study_year_order;

-- Q4a. Month-over-month on the date dimension (works once timestamps are complete; currently only Nov & Dec 2026 exist)
WITH monthly AS (
  SELECT dd.year, dd.month, COUNT(*) responses, SUM(f.dropout_risk) at_risk, ROUND(100.0*AVG(f.dropout_risk),1) risk_pct
  FROM fact_survey_response f JOIN dim_date dd USING(date_key) WHERE dd.is_unknown=0 GROUP BY dd.year, dd.month)
SELECT year, month, responses, risk_pct,
       LAG(risk_pct, 1)  OVER (ORDER BY year, month) AS prev_month_risk_pct,
       ROUND(risk_pct - LAG(risk_pct,1) OVER (ORDER BY year, month),1) AS mom_change_pts,
       ROUND(100.0*(responses - LAG(responses,1) OVER (ORDER BY year, month))/LAG(responses,1) OVER (ORDER BY year, month),1) AS mom_response_growth_pct,
       LAG(risk_pct, 12) OVER (ORDER BY year, month) AS same_month_last_year   -- YoY: NULL until 12+ months of data
FROM monthly;
-- Q4b. Day-over-day for the timestamped batch (the only time series available)
WITH daily AS (SELECT dd.full_date, COUNT(*) responses, ROUND(100.0*AVG(f.dropout_risk),1) risk_pct
               FROM fact_survey_response f JOIN dim_date dd USING(date_key) WHERE dd.is_unknown=0 GROUP BY dd.full_date)
SELECT full_date, responses, risk_pct, LAG(risk_pct) OVER (ORDER BY full_date) prev_day, LEAD(risk_pct) OVER (ORDER BY full_date) next_day,
       ROUND(risk_pct - LAG(risk_pct) OVER (ORDER BY full_date),1) AS dod_change_pts FROM daily;

-- Q5. NTILE: does dropout risk climb with the financial/workload stress index?
SELECT stress_quartile, COUNT(*) n, ROUND(MIN(stress_index),2) min_stress, ROUND(MAX(stress_index),2) max_stress,
       ROUND(100.0*AVG(dropout_risk),1) risk_pct,
       ROUND(100.0*AVG(dropout_risk) - LAG(100.0*AVG(dropout_risk)) OVER (ORDER BY stress_quartile),1) AS step_up_pts
FROM (SELECT stress_index, dropout_risk, NTILE(4) OVER (ORDER BY stress_index) AS stress_quartile FROM fact_survey_response)
GROUP BY stress_quartile ORDER BY stress_quartile;

-- Q6. Top-3 highest-risk segments (origin x funding) using ROW_NUMBER inside partitions
SELECT * FROM (
  SELECT o.origin, fs.funding_source, COUNT(*) n, ROUND(100.0*AVG(f.dropout_risk),1) risk_pct,
         ROW_NUMBER() OVER (PARTITION BY o.origin ORDER BY AVG(f.dropout_risk) DESC) AS rank_in_origin
  FROM fact_survey_response f JOIN dim_origin o USING(origin_key) JOIN dim_funding_source fs USING(funding_source_key)
  WHERE o.origin<>'Unknown' AND fs.funding_source<>'Unknown' GROUP BY o.origin, fs.funding_source HAVING COUNT(*)>=10)
WHERE rank_in_origin<=2 ORDER BY origin, rank_in_origin;
