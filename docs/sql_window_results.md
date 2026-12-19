### Q1. RANK vs DENSE_RANK: which funding sources carry the highest dropout risk?

| funding_source   |   n |   at_risk |   risk_pct |   risk_rank |   risk_dense_rank_10pct_bands |
|:-----------------|----:|----------:|-----------:|------------:|------------------------------:|
| My own work      |  71 |        40 |       56.3 |           1 |                             1 |
| Family           | 194 |        82 |       42.3 |           2 |                             2 |
| Scholarship      |  70 |        28 |       40   |           3 |                             2 |
| Loan or other    |  35 |        10 |       28.6 |           4 |                             3 |

### Q2. Rank the reasons students cite (among those who gave a reason)

| reason                |   cited |   share_pct |   reason_rank |   running_total |
|:----------------------|--------:|------------:|--------------:|----------------:|
| Money                 |      71 |        27.7 |             1 |              71 |
| Courses too difficult |      55 |        21.5 |             2 |             126 |
| Low motivation        |      38 |        14.8 |             3 |             164 |
| Work                  |      37 |        14.5 |             4 |             201 |
| Family                |      20 |         7.8 |             5 |             221 |
| Other                 |      18 |         7   |             6 |             239 |
| Health                |      17 |         6.6 |             7 |             256 |

### Q3. LAG / LEAD: study-year-over-study-year change in dropout risk (cohort "YoY")

| study_year      |   n |   risk_pct |   prev_year_risk_pct |   yoy_change_pts |   next_year_risk_pct |   avg_stress |   stress_change |   risk_rank |
|:----------------|----:|-----------:|---------------------:|-----------------:|---------------------:|-------------:|----------------:|------------:|
| Year 1          |  93 |       43   |                nan   |            nan   |                 47.4 |         2.72 |          nan    |           3 |
| Year 2          |  97 |       47.4 |                 43   |              4.4 |                 43.2 |         2.74 |            0.02 |           1 |
| Year 3          |  88 |       43.2 |                 47.4 |             -4.2 |                 36.8 |         2.91 |            0.17 |           2 |
| Year 4 or above |  68 |       36.8 |                 43.2 |             -6.4 |                nan   |         2.89 |           -0.02 |           4 |

### Q4a. Month-over-month on the date dimension (works once timestamps are complete; currently only Nov & Dec 2026 exist)

|   year |   month |   responses |   risk_pct |   prev_month_risk_pct |   mom_change_pts |   mom_response_growth_pct | same_month_last_year   |
|-------:|--------:|------------:|-----------:|----------------------:|-----------------:|--------------------------:|:-----------------------|
|   2026 |      11 |          44 |       27.3 |                 nan   |            nan   |                       nan |                        |
|   2026 |      12 |          11 |       63.6 |                  27.3 |             36.3 |                       -75 |                        |

### Q4b. Day-over-day for the timestamped batch (the only time series available)

| full_date   |   responses |   risk_pct |   prev_day |   next_day |   dod_change_pts |
|:------------|------------:|-----------:|-----------:|-----------:|-----------------:|
| 2026-11-29  |          36 |       30.6 |      nan   |       12.5 |            nan   |
| 2026-11-30  |           8 |       12.5 |       30.6 |       62.5 |            -18.1 |
| 2026-12-01  |           8 |       62.5 |       12.5 |       66.7 |             50   |
| 2026-12-02  |           3 |       66.7 |       62.5 |      nan   |              4.2 |

### Q5. NTILE: does dropout risk climb with the financial/workload stress index?

|   stress_quartile |   n |   min_stress |   max_stress |   risk_pct |   step_up_pts |
|------------------:|----:|-------------:|-------------:|-----------:|--------------:|
|                 1 |  94 |         1    |         2.33 |       16   |         nan   |
|                 2 |  94 |         2.33 |         2.67 |       39.4 |          23.4 |
|                 3 |  94 |         2.67 |         3.33 |       48.9 |           9.6 |
|                 4 |  93 |         3.33 |         5    |       69.9 |          21   |

### Q6. Top-3 highest-risk segments (origin x funding) using ROW_NUMBER inside partitions

| origin       | funding_source   |   n |   risk_pct |   rank_in_origin |
|:-------------|:-----------------|----:|-----------:|-----------------:|
| Another city | Scholarship      |  12 |       58.3 |                1 |
| Another city | My own work      |  12 |       50   |                2 |
| Phnom Penh   | My own work      |  20 |       45   |                1 |
| Phnom Penh   | Family           |  55 |       41.8 |                2 |
| Rural area   | My own work      |  31 |       64.5 |                1 |
| Rural area   | Family           |  99 |       38.4 |                2 |
