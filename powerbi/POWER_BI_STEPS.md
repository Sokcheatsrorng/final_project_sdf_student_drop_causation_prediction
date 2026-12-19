# Power BI – build, refresh, RLS and publish (≈ 45 min)

> A `.pbix` file can only be created inside Power BI Desktop, and publishing / scheduled refresh need *your* Microsoft account, so these steps are for you to click through. Everything it needs is already prepared in this folder.

## 1 · Load the star schema
1. Power BI Desktop ▸ **Get data ▸ Text/CSV** ▸ select all files in `star_schema_csv/` (or use `powerquery_github.m` for the refreshable version).
2. Model view – confirm these relationships (many-to-one, single direction, dimension → fact):
   `fact_survey_response[gender_key|study_year_key|origin_key|funding_source_key|living_key|transport_key|study_style_key|risk_key|date_key]` → matching `dim_*` key.
   `fact_dropout_reason[response_key]` → `fact_survey_response[response_key]` and `fact_dropout_reason[reason_key]` → `dim_dropout_reason[reason_key]`.
3. Sort `dim_study_year[study_year]` by `study_year_order`.

## 2 · DAX
Create a blank table **_Measures** and paste every measure from `dax_measures.dax`.

## 3 · Report pages (suggested)
| Page | Visuals |
|---|---|
| 1 Overview | Cards: Total Responses, At Risk %, Avg Stress Index; donut At-risk vs Not; bar At Risk % by funding source (with `Risk Colour` conditional format); slicers: origin, study year, gender |
| 2 Drivers | Clustered bar: Avg money stress / workload stress / completion confidence by `dim_risk_status[risk_label]`; scatter stress index vs completion confidence; decomposition tree on At Risk % |
| 3 Reasons | Bar of `Reason Share` by `dim_dropout_reason[reason]`; Top Reason card |
| 4 Cohort | Line/column: At Risk % and `Cohort YoY Change (pts)` by study year; table with `Funding Risk Rank` |

## 4 · Row-level security
Follow `rls_roles.md` (Modeling ▸ Manage roles ▸ **View as** to test).

## 5 · Publish + scheduled refresh (real-time-ish updates)
1. Home ▸ **Publish** ▸ choose a workspace (My workspace is fine).
2. Service ▸ dataset ▸ **Settings ▸ Data source credentials** – GitHub raw / OneDrive CSV: *Anonymous* (public) or *OAuth2* (OneDrive).
3. **Scheduled refresh** ▸ On ▸ e.g. daily, add times ▸ Apply. (Local files need an on-premises gateway – avoid by using GitHub raw or OneDrive.)
4. Report ▸ **Share / File ▸ Publish to web** (or copy the report link) ⇒ paste that URL in your submission form.
5. Screenshot the *Refresh history* page showing a successful refresh – examiners like proof.
