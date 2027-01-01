# Marketing A/B Testing - Conversion Analysis

## Project Overview

This project analyzes marketing A/B testing data to evaluate whether users shown advertisements (`ad`) convert at a higher rate than users shown public service announcements (`psa`).

Using Python, SQL and Excel, the project investigates conversion rates, advertising exposure, day and hour patterns, and experiment validity to generate actionable business insights. It includes an executed notebook, SQL queries, an Excel workbook with live formulas, dashboards (the main dashboard is `images/marketing_ab_dashboard.png`), and a full written report (Word and PDF).

## Business Problem

Marketing teams need to understand whether advertising campaigns improve conversion performance compared with a public service announcement experience.

This project answers the following questions:

- Does the ad group have a higher conversion rate than the PSA group?
- How does conversion behavior vary with the total number of ads viewed?
- Which days and hours are associated with higher conversion rates?
- Is the observed difference in conversion rates statistically significant?
- Was the experiment set up soundly enough to trust the result?
- What recommendations can improve marketing campaign performance?

## Dataset Description

The dataset contains 588,101 user records (Kaggle "Marketing A/B Testing"): 564,577 in the ad group (96.0%) and 23,524 in the PSA group (4.0%).

| Column | Description |
|---|---|
| `user_id` | Unique user identifier |
| `test_group` | Experiment group: `ad` or `psa` |
| `converted` | Whether the user converted (`True` / `False` in the raw file, `1` / `0` in the cleaned file) |
| `total_ads` | Total advertisements recorded for the user |
| `most_ads_day` | Day on which the user saw the most ads |
| `most_ads_hour` | Hour of the day associated with the most ads |

The unnecessary index column from the original dataset was removed during cleaning. Data quality checks found 0 missing values, 0 duplicate rows and 0 duplicate user IDs. See [`data/README.md`](data/README.md).

## Tools and Technologies

- **Python** - analysis and automation (pandas, NumPy, SciPy, Matplotlib)
- **SQL** - 8 queries validated against the data (`sql/ab_test_queries.sql`)
- **Excel** - summary workbook with live formulas and charts (`excel/marketing_ab_summary.xlsx`)
- **Power BI** - rebuild guide with DAX measures (`docs/powerbi_guide.md`)
- **Jupyter Notebook** - exploratory data analysis (`notebooks/marketing_ab_eda.ipynb`, executed with outputs)

## Project Workflow

1. Data loading and inspection
2. Data cleaning and validation
3. Exploratory data analysis (EDA)
4. Conversion-rate calculation
5. Ad exposure analysis
6. Day-of-week and hourly analysis
7. A/B testing hypothesis analysis (z-test, confidence intervals, Bayesian cross-check)
8. Experiment validity checks and segment analysis (multiple-comparison corrected)
9. Regression analysis
10. Data visualization and dashboard development
11. Business recommendations and reporting

## Key Results

| Metric | Result |
|---|---:|
| Total records | 588,101 |
| Ad group conversion rate | 2.555% (14,423 / 564,577) |
| PSA group conversion rate | 1.785% (420 / 23,524) |
| Absolute conversion-rate difference | 0.769 percentage points (95% CI 0.60 to 0.94) |
| Relative lift compared with PSA | 43.1% (95% CI 30% to 58%) |
| z-statistic / p-value | 7.37 / 1.7e-13 |
| Incremental conversions in the ad group | about 4,343 (~30% of ad-group conversions) |

A two-sided two-proportion z-test found a statistically significant difference between the observed group conversion rates (p < 0.001). A Bayesian cross-check gives a probability above 99.99% that the ad rate exceeds the PSA rate.

These findings describe the supplied dataset. A causal interpretation depends on valid experiment randomization, accurate tracking, and sound experimental design.

## Statistical Hypothesis

**Null hypothesis (H0):** The conversion rates of the ad and PSA groups are equal.

**Alternative hypothesis (H1):** The conversion rates of the ad and PSA groups are different.

**Significance level:** 0.05

The observed difference is statistically significant at the 5% level.

## Key Findings

### 1. Experiment validity

- The observed split (96.0% / 4.0%) matches a 96/4 allocation (no sample-ratio mismatch, p = 1.00).
- Average ads seen is nearly identical across groups (24.8 vs 24.8). Day and hour mixes differ slightly (Cramer's V about 0.02); re-weighting the PSA group to the ad group's day-by-hour mix changes the lift from 43.1% to 44.5%, so the conclusion is unchanged.

### 2. Ad exposure is where the lift appears

Conversion rises steeply with ads viewed, but the Ad-vs-PSA gap exists only for heavier users. Significance is Holm-corrected for multiple comparisons.

| Ads viewed | Ad users | PSA users | Ad CR | PSA CR | Uplift (pp) | Significant |
|---|---:|---:|---:|---:|---:|:---:|
| 1 | 54,298 | 2,308 | 0.16% | 0.13% | +0.03 | No |
| 2-5 | 115,664 | 5,553 | 0.29% | 0.34% | -0.05 | No |
| 6-10 | 79,537 | 3,415 | 0.49% | 0.67% | -0.19 | No |
| 11-20 | 123,334 | 4,150 | 0.84% | 0.82% | +0.02 | No |
| 21-50 | 125,541 | 5,235 | 2.92% | 2.18% | +0.74 | Yes |
| 51-100 | 44,149 | 1,853 | 11.63% | 5.77% | +5.86 | Yes |
| >100 | 22,054 | 1,010 | 17.14% | 11.88% | +5.25 | Yes |

Users who converted saw far more ads (mean 84 vs 23). Because ads viewed is recorded after assignment and heavy users are likely more engaged, this is an association, not proof that more ads cause more conversions.

### 3. Day of week

| Day | Ad CR | PSA CR | Uplift (pp) | Relative lift | Significant |
|---|---:|---:|---:|---:|:---:|
| Monday | 3.32% | 2.26% | +1.07 | +47% | Yes |
| Tuesday | 3.04% | 1.44% | +1.60 | +111% | Yes |
| Wednesday | 2.54% | 1.58% | +0.96 | +61% | Yes |
| Thursday | 2.16% | 2.02% | +0.14 | +7% | No |
| Friday | 2.25% | 1.63% | +0.62 | +38% | Yes |
| Saturday | 2.13% | 1.40% | +0.73 | +52% | Yes |
| Sunday | 2.46% | 2.06% | +0.40 | +20% | No |

Monday has the highest ad-group conversion rate and Tuesday the largest uplift; Thursday and Sunday show no reliable difference.

### 4. Hour of day

Ad-group conversion peaks around 16:00 (3.09%) and is lowest overnight. Only one hour is individually significant after correction, and overnight PSA cells are very small, so hourly patterns are shown for context and should not drive decisions.

### 5. Regression check

Adjusting for ads viewed, weekend and part of day, ad users have 1.50x the odds of converting (95% CI 1.36-1.66). The ad x exposure interaction is significant (odds ratio 1.20), consistent with the benefit growing with exposure.

## Business Recommendations

- Validate the experiment design and tracking before making campaign decisions.
- Keep the ad experience: it delivers a meaningful uplift in this test. Evaluate campaign spend, revenue, and cost per incremental conversion before scaling advertising (not available in this dataset).
- Run a follow-up controlled experiment that randomizes ad frequency (for example caps of 10 / 25 / 50 / 100) rather than assuming additional impressions directly cause conversions.
- Weight delivery toward Monday-Wednesday, where the uplift is strongest, and investigate why Thursday and Sunday show no reliable lift.
- Enlarge the control group in future tests. Detecting a 0.5 pp difference at a 1.79% baseline needs about 12,520 users per group, so a 10-20% holdout would make segment-level decisions far more reliable.
- Use clearly defined primary metrics, guardrails and stopping rules in future experiments.

## Limitations

- The dataset does not contain advertising spend, revenue, or profit.
- The control is a PSA, not "no ad": the test measures ads versus a neutral message.
- Exposure, day and hour are recorded after assignment and may be influenced by user intent or targeting.
- The PSA group is small (4%), so segment estimates (especially heavy-exposure and overnight) are wide.
- Statistical significance does not necessarily imply commercial significance.
- Results may not generalize to other campaigns or populations.

## Repository Structure

```text
Marketing_AB_Testing/
├── data/
│   ├── marketing_AB_cleaned.csv        # cleaned data (committed)
│   ├── marketing_AB.csv                # raw Kaggle file (download, not committed)
│   └── README.md
├── notebooks/
│   └── marketing_ab_eda.ipynb          # executed notebook with outputs
├── src/
│   ├── analyze_marketing_ab.py         # main script: cleaning, EDA tables, z-test, base charts
│   ├── data_prep.py  stats_utils.py  ab_test.py  eda.py        # extended analysis
│   └── dashboard.py  build_excel.py  build_notebook.py  build_report.py  config.py
├── sql/
│   └── ab_test_queries.sql
├── excel/
│   └── marketing_ab_summary.xlsx
├── images/
│   ├── marketing_ab_dashboard.png      # main dashboard
│   ├── conversion_rate_comparison.png  conversion_by_exposure.png
│   ├── conversion_by_exposure_and_group.png  conversion_by_day.png  conversion_by_hour.png
│   ├── eda/  ab_test/  dashboard/
├── outputs/
│   ├── ab_test_results.csv  group_performance.csv  analysis_summary.txt
│   ├── conversion_by_day.csv  conversion_by_hour.csv  conversion_by_day_and_hour.csv
│   ├── conversion_by_exposure.csv  conversion_by_exposure_and_group.csv
│   ├── data_quality_summary.csv  descriptive_statistics.csv  missing_values_before_cleaning.csv
│   ├── metrics.json  data_quality.json  segment_tables/
├── reports/
│   ├── Marketing_AB_Testing_Report.docx
│   └── Marketing_AB_Testing_Report.pdf
├── docs/
│   └── powerbi_guide.md
├── run_all.py
├── README.md
├── requirements.txt
└── .gitignore
```

## Installation and Usage

1. Install Python 3.10 or later (developed on 3.12).
2. Clone or download the repository.
3. Download the Kaggle "Marketing A/B Testing" dataset and save it as `data/marketing_AB.csv`.
4. Open a terminal in the project directory and install the required libraries:

```bash
pip install -r requirements.txt
```

5. Run the core analysis script (cleaning, tables, z-test, base charts):

```bash
python src/analyze_marketing_ab.py
```

6. Or regenerate everything (tables, figures, dashboards, Excel, notebook, Word and PDF report):

```bash
python run_all.py
```

7. Open the exploratory analysis notebook:

```bash
jupyter notebook notebooks/marketing_ab_eda.ipynb
```

## Conclusion

The ad group achieved a higher observed conversion rate than the PSA group in the supplied dataset (2.555% vs 1.785%), and the difference is statistically significant and robust to the validity and sensitivity checks performed. The lift is concentrated among users who saw 21 or more ads and is strongest early in the week. Further experimentation and profitability analysis are recommended before making a production decision.

## Author

**Gautam Kurpatwar**

GitHub: https://github.com/GK3210
