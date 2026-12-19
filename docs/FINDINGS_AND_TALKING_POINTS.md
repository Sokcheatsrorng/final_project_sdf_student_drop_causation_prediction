# Findings & talking points – Why students think about dropping out of their major

**Data:** 375 survey responses · 38 raw columns · cleaned to 100 % completeness (timestamp kept blank on purpose).
**Target:** `dropout_risk` = 1 when the student reports dropout thoughts (`dropout_thoughts_code` ≥ 2) → **163 students (43.5 %)**.

## 1. Headline results
| # | Finding | Evidence |
|---|---|---|
| 1 | At-risk students are far more **money-stressed** (3.30 vs 2.39 / 5) | Welch t = 7.42, p < 0.001 (Excel & Python agree) |
| 2 | They are far **less confident** of finishing (3.11 vs 4.52 / 5) | t = −15.10, p < 0.001 |
| 3 | Money stress differs by who pays: **own work 3.31**, family 2.76, scholarship 2.59, loan/other 2.29 | ANOVA F = 7.01, p = 0.0001 |
| 4 | Risk depends on funding source: **own-work 56 %** vs family 42 %, scholarship 40 %, loan/other 29 % | χ² = 8.41, df = 3, p = 0.038 |
| 5 | Risk does **not** depend on origin (Phnom Penh / other city / rural) | χ² = 1.12, df = 2, p = 0.57 |
| 6 | 8-variable regression explains **70 %** of dropout-thought severity (R² = 0.70, F p < 1e-90). Strongest: completion confidence (−0.36), failed courses (+0.27), attendance (−0.19), money stress (+0.14) | Excel LINEST = statsmodels (identical) |
| 7 | Risk climbs steadily with the stress index: **16 % → 39 % → 49 % → 70 %** across quartiles | SQL NTILE(4) |
| 8 | Reasons given: money 28 % of mentions, courses too difficult 22 %, low motivation 15 %, work 15 % | SQL RANK |
| 9 | ML confirms it: logistic AUC 0.84 (test) / 0.90 (5-fold CV); decision tree accuracy 0.81; random forest AUC 0.90. Tree splits first on completion confidence, then attendance, then money stress | notebook 03 |

## 2. Recommendations
1. **Early-warning screen** – two questions (completion confidence ≤ 3, attendance band low) flag most at-risk students.
2. **Target self-funded students** with work-study, fee-instalment plans and flexible timetables (highest stress and risk).
3. **Academic recovery** – tutoring for students with failed courses (largest per-unit effect after confidence).
4. **Don’t target by geography** – origin is not associated with risk.
5. Solver sheet (illustrative costs): the best use of a $60k budget funds mentoring first, then tutoring.

## 3. Honest limitations (say these in the presentation)
* **Target leakage:** `dropout_risk` is *defined* from `dropout_thoughts_code`, and the reason columns exist only because of it, so all were excluded from the ML features.
* **Completion confidence** is close to a restatement of the outcome; the model without it still reaches CV AUC 0.88.
* **Rows 1-55 are different:** only they have timestamps and they lack commute/parent-education answers (older form version?). Those 55 values were mode-imputed and flagged.
* **Only 55 timestamps** → true MoM/YoY impossible; SQL uses study-year cohorts as the ordered period.
* Cross-sectional, self-reported survey: results are **associations**, not causes. Solver effect sizes/costs are **assumptions**.
* Code meanings (age band, hours bands…) were not supplied – fill the “▶” cells in `8_Data_Dictionary` from your questionnaire.
