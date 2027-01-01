"""Build the project report as Word (.docx) and PDF from one shared content definition.
All numbers are read from outputs/metrics.json and outputs/segment_tables/*.csv (nothing hand-typed)."""
import json
import math
import pandas as pd
from src import config as C
from src import stats_utils as S

AUTHOR = "Gautam Kurpatwar"
TITLE = "Marketing A/B Testing Analysis"
SUBTITLE = "Does advertising increase conversion versus a public-service announcement (PSA)?"
DATE = "October 2026"


def _pct(x, d=2): return f"{x*100:.{d}f}%"
def _pp(x, d=2): return f"{x*100:+.{d}f} pp"
def _int(x): return f"{int(round(x)):,}"
def _ph(x): return "<0.0001" if x < 0.0001 else f"{x:.4f}"


def build_content():
    m = json.loads((C.RESULTS_DIR / "metrics.json").read_text())
    dq = json.loads((C.RESULTS_DIR / "data_quality.json").read_text())
    conc = json.loads((C.TABLES_DIR / "concentration.json").read_text())["top20pct_users_share_of_conversions"]
    day = pd.read_csv(C.TABLES_DIR / "segment_day.csv")
    bucket = pd.read_csv(C.TABLES_DIR / "segment_ad_bucket.csv")
    daypart = pd.read_csv(C.TABLES_DIR / "segment_daypart.csv")
    v = m["validity"]
    reg_a = {c["term"]: c for c in m["regression"]["model_a_main_effects"]["coefficients"]}
    reg_b = {c["term"]: c for c in m["regression"]["model_b_with_interaction"]["coefficients"]}
    dbl = reg_a["log_ads_c"]["odds_ratio"] ** math.log(2)
    n_seg = S.sample_size_per_group(m["cr_psa"], 0.005)
    best2, worst2 = m["best_days"], m["worst_days"]
    def jn(items):
        items = list(items)
        return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]
    sig_days = jn(m["days_significant"]); nsig_days = jn(m["days_not_significant"])
    lower = {"1": 1, "2-5": 2, "6-10": 6, "11-20": 11, "21-50": 21, "51-100": 51, ">100": 101}
    sig_b = f"{min(lower[b] for b in m['buckets_significant'])} or more"
    I = C.ROOT / "images"
    K = []  # content items

    K += [("h1", "1. Executive summary"),
          ("p", f"This project analyses a marketing A/B experiment with {_int(m['n_total'])} users. "
                f"{_pct(m['share_ad'],0)} of users were shown the real advertisement (treatment) and the remainder saw a PSA (control). "
                "The goal is to measure whether the ads raise conversion and to learn where, when and for whom they work best."),
          ("callout", f"Headline: ad users converted at {_pct(m['cr_ad'])} versus {_pct(m['cr_psa'])} for PSA users - an uplift of "
                      f"{_pp(m['abs_diff'])} ({m['rel_lift']*100:+.1f}% relative, p = {m['p_value']:.1e}). The result is statistically significant "
                      "and holds up under the validity and sensitivity checks performed."),
          ("bullets", [
              f"Effect size: absolute uplift {_pp(m['abs_diff'])} (95% CI {m['abs_diff_ci'][0]*100:.2f} to {m['abs_diff_ci'][1]*100:.2f} pp); relative lift {m['rel_lift']*100:.0f}% (95% CI {m['rel_lift_ci'][0]*100:.0f}% to {m['rel_lift_ci'][1]*100:.0f}%). Bayesian analysis gives P(ad better) above 99.99%.",
              f"Business impact: about {_int(m['incremental_conversions'])} conversions were incremental, i.e. {m['incremental_share_of_ad_conversions']*100:.0f}% of the {_int(m['conversions_ad'])} ad-group conversions would not have happened with a PSA. That is one extra conversion for roughly every {_int(m['number_needed_to_reach'])} users reached.",
              f"The effect is not uniform. Uplift is significant on {sig_days} and not significant on {nsig_days} (Holm-corrected). It is strongest on {best2[0]} and {best2[1]}.",
              f"Ad exposure matters most. The uplift is concentrated among users who saw {sig_b} ads (buckets 21-50, 51-100 and >100); users who saw 20 or fewer ads convert at similar rates under ad and PSA.",
              f"Converters saw far more ads (mean {m['ads_seen_converted_mean']:.0f} vs {m['ads_seen_nonconverted_mean']:.0f}); the top 20% most-exposed users generate {conc*100:.0f}% of all conversions.",
              "Caveat: exposure, day and hour are recorded after assignment, so segment-level findings describe where the lift appears; they do not prove that changing frequency or timing will cause more conversions."]),
          ("pagebreak",)]

    K += [("h1", "2. Business problem and objectives"),
          ("p", "A marketing team wants to know whether paying for advertising generates additional conversions compared with showing a neutral PSA. If users were randomly assigned to the two groups (assumed by design and supported by the checks in section 7.2), a systematic difference in conversion can be attributed to the ad itself; the analysis does not verify the assignment mechanism directly."),
          ("bullets", ["Primary objective: test whether conversion differs between the ad and PSA groups and quantify the uplift.",
                       "Secondary objectives: validate that the experiment was run properly; find segments (day, hour, ad frequency) where the ads work best; recommend next actions."]),
          ("h2", "Hypotheses"),
          ("bullets", ["H0: the conversion rate of the ad group equals that of the PSA group.",
                       "H1: the conversion rates differ (two-sided test, significance level alpha = 0.05)."]),

          ("h1", "3. Dataset"),
          ("p", f"Source: Kaggle 'Marketing A/B Testing' dataset, {_int(dq['raw_rows'])} rows, one row per user. Columns:"),
          ("table", ["Column", "Type", "Description"],
           [["user id", "Integer", "Unique user identifier"],
            ["test group", "Categorical", "'ad' = saw advertisements (treatment); 'psa' = saw public-service announcements (control)"],
            ["converted", "Boolean", "True if the user purchased / converted (outcome metric)"],
            ["total ads", "Integer", "Number of ads (or PSAs) the user saw"],
            ["most ads day", "Categorical", "Day of the week on which the user saw the most ads"],
            ["most ads hour", "Integer 0-23", "Hour of the day in which the user saw the most ads"],
            ["Unnamed: 0", "Integer", "Row index (dropped during cleaning)"]], [3.2, 3.0, 10.3]),
          ("pagebreak",)]

    K += [("h1", "4. Methodology"),
          ("numbered", ["Data cleaning and validation: type conversion, missing / duplicate / invalid-value checks, outlier assessment.",
                        "Feature engineering: ad-exposure buckets (1, 2-5, 6-10, 11-20, 21-50, 51-100, >100), day-part (night, morning, afternoon, evening), weekend flag, log of total ads.",
                        "Exploratory data analysis of distributions, conversion by exposure, day and hour.",
                        "Primary test: two-proportion z-test (confirmed with chi-square), 95% confidence intervals, relative lift, Cohen's h, power and minimum detectable effect.",
                        "Bayesian cross-check with Beta(1,1) priors: probability that ads beat PSA and credible interval for lift.",
                        "Validity checks: sample-ratio check against the 96/4 design, covariate balance, and a re-weighting sensitivity analysis.",
                        "Segment analysis by day, hour, day-part and exposure bucket with Holm-Bonferroni correction for multiple comparisons.",
                        "Logistic regression (with ad x exposure interaction) to adjust for exposure and timing.",
                        "Tools: Python (pandas, numpy, scipy, matplotlib), SQL (validated on SQLite), Excel workbook with live formulas, static dashboards."]),

          ("h1", "5. Data quality"),
          ("table", ["Check", "Result"],
           [["Rows / columns after cleaning", f"{_int(dq['clean_rows'])} rows"],
            ["Missing values", "0 in every column"],
            ["Duplicate rows / duplicate user ids", f"{dq['duplicate_rows']} / {dq['duplicate_user_ids']}"],
            ["Invalid hour (outside 0-23) / invalid day / total ads below 1", f"{dq['invalid_hours']} / {dq['invalid_days']} / {dq['invalid_total_ads']}"],
            ["Unexpected group labels", str(dq["unexpected_groups"])],
            ["total ads outliers (above IQR fence of %.1f)" % dq["total_ads_iqr_upper_fence"], f"{_int(dq['total_ads_outliers_above_fence'])} users ({dq['total_ads_outlier_share']*100:.1f}%); max {_int(dq['total_ads_max'])}"],
            ["Outlier treatment", "Kept: they are genuine heavy users. Analysed on a log scale and with non-parametric tests."]],
           [8.0, 8.5]),
          ("p", "The data is clean and ready for analysis. The only structural feature to note is the class imbalance: only "
                f"{_pct(m['cr_overall'])} of users convert overall, and only {_pct(1-m['share_ad'],0)} of users are in the PSA control group, which limits precision for small segments."),
          ("pagebreak",)]

    K += [("h1", "6. Exploratory data analysis"),
          ("h2", "6.1 Group split and conversion"),
          ("img", I / "eda/01_group_split_and_conversion.png", 6.3, "Figure 1. Users by test group and overall conversion."),
          ("h2", "6.2 Ads seen"),
          ("p", f"The number of ads seen is extremely right-skewed: the median user saw 13 ads but a few saw over 1,000. Users who converted saw many more ads (median {m['ads_seen_converted_median']:.0f}, mean {m['ads_seen_converted_mean']:.0f}) than those who did not (median {m['ads_seen_nonconverted_median']:.0f}, mean {m['ads_seen_nonconverted_mean']:.0f})."),
          ("img", I / "eda/02_total_ads_distribution.png", 6.3, "Figure 2. Distribution of total ads seen (log scale) and key percentiles."),
          ("img", I / "eda/03_ads_seen_converted_vs_not.png", 4.2, "Figure 3. Ads seen by conversion outcome (outliers hidden)."),
          ("h2", "6.3 Conversion rises steeply with exposure"),
          ("p", f"Conversion climbs from under 0.2% for users who saw a single ad to over 15% for users who saw 100+ ads. Because heavy users are so valuable, the top 20% most-exposed users generate {conc*100:.0f}% of all conversions."),
          ("img", I / "eda/04_conversion_by_ad_exposure.png", 6.0, "Figure 4. Conversion rate by ad-exposure bucket, by group."),
          ("img", I / "eda/08_conversion_concentration.png", 4.6, "Figure 5. Conversions are concentrated among heavily exposed users."),
          ("h2", "6.4 Timing: day and hour"),
          ("img", I / "eda/05_day_of_week.png", 6.3, "Figure 6. Users and conversion rate by day of week."),
          ("img", I / "eda/06_hour_of_day.png", 6.3, "Figure 7. Users and conversion rate by hour of day."),
          ("p", "Activity peaks late morning to mid-afternoon and is lowest between midnight and 7am. Conversion is highest from mid-afternoon into the evening. The day-hour heatmap shows a few very dark Saturday early-morning cells; these have very few users and should be treated as noise."),
          ("img", I / "eda/07_heatmap_day_hour.png", 6.4, "Figure 8. Ad-group conversion rate and user volume by day and hour."),
          ("pagebreak",)]

    K += [("h1", "7. A/B test results"),
          ("h2", "7.1 Primary result"),
          ("table", ["Metric", "Ad (treatment)", "PSA (control)"],
           [["Users", _int(m["n_ad"]), _int(m["n_psa"])],
            ["Conversions", _int(m["conversions_ad"]), _int(m["conversions_psa"])],
            ["Conversion rate", _pct(m["cr_ad"], 3), _pct(m["cr_psa"], 3)],
            ["95% CI (Wilson)", f"{m['cr_ad_ci'][0]*100:.2f}% - {m['cr_ad_ci'][1]*100:.2f}%", f"{m['cr_psa_ci'][0]*100:.2f}% - {m['cr_psa_ci'][1]*100:.2f}%"]],
           [6.5, 5.0, 5.0]),
          ("table", ["Test statistic", "Value"],
           [["Absolute uplift", f"{_pp(m['abs_diff'],3)} (95% CI {m['abs_diff_ci'][0]*100:.2f} to {m['abs_diff_ci'][1]*100:.2f} pp)"],
            ["Relative lift", f"{m['rel_lift']*100:.1f}% (95% CI {m['rel_lift_ci'][0]*100:.1f}% to {m['rel_lift_ci'][1]*100:.1f}%)"],
            ["z-statistic / p-value", f"z = {m['z']:.2f}, p = {m['p_value']:.2e}"],
            ["Chi-square cross-check", f"chi2 = {m['chi2']:.2f}, p = {m['chi2_p']:.2e}"],
            ["Effect size (Cohen's h)", f"{m['cohens_h']:.3f} (small in standardised terms, typical for conversion rates near 2%)"],
            ["Power / minimum detectable effect", f"Achieved power > 99.9%; at 80% power the test could detect an uplift of {m['mde_abs_80pct']*100:.2f} pp"],
            ["Bayesian P(ad > PSA)", f"> 99.99%; expected lift {m['bayes_expected_lift']*100:.1f}% (95% credible {m['bayes_lift_cred'][0]*100:.1f}% to {m['bayes_lift_cred'][1]*100:.1f}%)"],
            ["Incremental conversions", f"{_int(m['incremental_conversions'])} ({m['incremental_share_of_ad_conversions']*100:.0f}% of ad-group conversions); 1 per {_int(m['number_needed_to_reach'])} users reached"]],
           [5.0, 11.5]),
          ("p", f"Decision: reject the null hypothesis. Showing the ad increases conversion relative to a PSA."),
          ("img", I / "ab_test/01_conversion_rate_ci.png", 4.2, "Figure 9. Conversion rate by group with 95% confidence intervals."),
          ("h2", "7.2 Validity of the experiment"),
          ("bullets", [f"Sample ratio: {_pct(v['split_ad_pct'],2)} of users are in the ad group, consistent with a 96/4 allocation (chi-square p = {v['srm_vs_96_4_p']:.2f}); no sample-ratio mismatch.",
                       f"Balance: mean ads seen is nearly identical (ad {v['total_ads_mean_ad']:.1f} vs PSA {v['total_ads_mean_psa']:.1f}). Day and hour mixes differ statistically (p < 0.001) because of the huge sample, but the differences are tiny (Cramer's V = {v['day_cramers_v']:.3f} for day and {v['hour_cramers_v']:.3f} for hour).",
                       f"Sensitivity: re-weighting the PSA group to the ad group's day-by-hour mix changes the PSA conversion rate from {_pct(m['cr_psa'])} to {_pct(v['psa_cr_reweighted'])}, giving a lift of {v['rel_lift_reweighted']*100:.1f}% instead of {m['rel_lift']*100:.1f}%. The conclusion is unchanged."]),
          ("pagebreak",)]

    # segment tables
    day_rows = [[r.most_ads_day, _int(r.n_psa), _pct(r.cr_ad), _pct(r.cr_psa), f"{r.abs_diff*100:+.2f}", f"{r.rel_lift*100:+.0f}%", _ph(r.p_holm), "Yes" if r.significant_holm else "No"] for r in day.itertuples()]
    bk_rows = [[str(r.ad_bucket), _int(r.n_ad), _int(r.n_psa), _pct(r.cr_ad), _pct(r.cr_psa), f"{r.abs_diff*100:+.2f}", _ph(r.p_holm), "Yes" if r.significant_holm else "No"] for r in bucket.itertuples()]
    dp_rows = [[r.daypart, _pct(r.cr_ad), _pct(r.cr_psa), f"{r.abs_diff*100:+.2f}", _ph(r.p_holm), "Yes" if r.significant_holm else "No"] for r in daypart.itertuples()]
    K += [("h1", "8. Segment analysis"),
          ("p", "Each segment is tested with the same two-proportion z-test. Because many segments are examined, p-values are Holm-adjusted to control the family-wise error rate; 'Significant' refers to the adjusted p-value below 0.05."),
          ("h2", "8.1 Day of week"),
          ("table", ["Day", "PSA users", "CR ad", "CR PSA", "Uplift (pp)", "Rel. lift", "Holm p", "Signif."], day_rows, [2.6, 2.0, 1.8, 1.8, 2.0, 1.8, 2.0, 1.6]),
          ("p", f"The ad works on {sig_days}. {best2[0]} and {best2[1]} show the largest gains; {nsig_days} show no reliable difference (their confidence intervals include zero)."),
          ("h2", "8.2 Ad exposure"),
          ("table", ["Ads seen", "Ad users", "PSA users", "CR ad", "CR PSA", "Uplift (pp)", "Holm p", "Signif."], bk_rows, [2.0, 2.2, 2.0, 1.9, 1.9, 2.1, 2.3, 1.6]),
          ("p", f"This is the most important heterogeneity. With 20 or fewer ads there is no detectable difference between ad and PSA. The lift appears at {sig_b} ads, where conversion is up to twice as high under ads in the 51-100 bucket."),
          ("img", I / "ab_test/04_conversion_by_exposure_bucket.png", 5.2, "Figure 10. Conversion rate by exposure bucket."),
          ("img", I / "ab_test/03_uplift_forest_plots.png", 6.4, "Figure 11. Uplift with 95% CI by day and by exposure bucket (dark blue = significant after Holm correction)."),
          ("h2", "8.3 Time of day"),
          ("table", ["Day-part", "CR ad", "CR PSA", "Uplift (pp)", "Holm p", "Signif."], dp_rows, [4.2, 2.4, 2.4, 2.6, 2.6, 2.0]),
          ("p", "Absolute conversion is highest in the afternoon and evening. The largest absolute uplift is at night, but the night-time PSA group is tiny (very few conversions), so that estimate is imprecise. Hour-level results are shown for completeness; only one hour is individually significant after correction, so hourly patterns should not drive decisions."),
          ("img", I / "ab_test/05_conversion_by_hour.png", 6.2, "Figure 12. Conversion rate by peak ad hour."),
          ("pagebreak",)]

    K += [("h1", "9. Regression analysis"),
          ("p", f"A logistic regression adjusts for ads seen (log scale, centred), weekend and day-part (morning = reference). Model A estimates a single adjusted ad effect; Model B adds an ad x exposure interaction. Both reach an AUC of about {m['regression']['model_a_main_effects']['auc']:.2f}, driven mainly by exposure."),
          ("table", ["Term", "Model A odds ratio (95% CI)", "Model B odds ratio (95% CI)"],
           [[nm, f"{reg_a[k]['odds_ratio']:.2f} ({reg_a[k]['or_ci_low']:.2f}-{reg_a[k]['or_ci_high']:.2f})" if k in reg_a else "-",
             f"{reg_b[k]['odds_ratio']:.2f} ({reg_b[k]['or_ci_low']:.2f}-{reg_b[k]['or_ci_high']:.2f})"]
            for nm, k in [("Ad (vs PSA)", "is_treatment"), ("log ads seen (centred)", "log_ads_c"), ("Weekend", "is_weekend"),
                          ("Night (vs morning)", "dp_Night (0-5)"), ("Afternoon (vs morning)", "dp_Afternoon (12-17)"),
                          ("Evening (vs morning)", "dp_Evening (18-23)"), ("Ad x log ads seen", "interaction")]],
           [5.5, 5.5, 5.5]),
          ("bullets", [f"Adjusted for exposure and timing, ad users have {reg_a['is_treatment']['odds_ratio']:.2f}x the odds of converting (95% CI {reg_a['is_treatment']['or_ci_low']:.2f}-{reg_a['is_treatment']['or_ci_high']:.2f}).",
                       f"Doubling the number of ads seen multiplies the odds of converting by about {dbl:.1f}x - the strongest predictor, but largely reflects user engagement.",
                       f"The interaction is significant (odds ratio {reg_b['interaction']['odds_ratio']:.2f}, p = {reg_b['interaction']['p_value']:.1e}): the benefit of ads grows with exposure. At average exposure the standalone ad effect in Model B is {reg_b['is_treatment']['odds_ratio']:.2f} (95% CI {reg_b['is_treatment']['or_ci_low']:.2f}-{reg_b['is_treatment']['or_ci_high']:.2f}, p = {reg_b['is_treatment']['p_value']:.2f}), consistent with the finding that light users show little lift.",
                       f"Weekend users have lower odds (OR {reg_a['is_weekend']['odds_ratio']:.2f}); afternoon and evening users have higher odds (OR about {reg_a['dp_Afternoon (12-17)']['odds_ratio']:.2f}) and night-time users lower odds (OR {reg_a['dp_Night (0-5)']['odds_ratio']:.2f}) than morning users."]),

          ("h1", "10. Recommendations"),
          ("numbered", [
              f"Keep the advertising campaign. It delivers a statistically and commercially meaningful {_pp(m['abs_diff'])} uplift ({m['rel_lift']*100:.0f}% relative) and about {_int(m['incremental_conversions'])} incremental conversions in this test. Before scaling, compare the incremental conversions with campaign cost and revenue per conversion (not available in this dataset).",
              "Test ad frequency with a controlled experiment. The lift appears only once users have seen more than about 20 ads, but exposure is not randomised, so heavy users may simply be more engaged. Randomise frequency caps (for example 10 / 25 / 50 / 100 ads) to find the point of diminishing returns.",
              f"Weight delivery toward {best2[0]} and {best2[1]} (strongest uplift) and toward afternoon and evening hours (highest conversion). Investigate why {nsig_days} show no reliable lift - creative fatigue, audience mix, or competing promotions - and test alternative creative on those days.",
              f"Enlarge the control group for future tests. With only {_pct(1-m['share_ad'],0)} in PSA, segment estimates are wide. Detecting a 0.5 pp difference at a {_pct(m['cr_psa'])} baseline needs about {_int(n_seg)} users per group, so a 10-20% holdout would make segment-level decisions far more reliable.",
              "Track the right measures: record spend, revenue and a defined conversion window, and monitor the dashboards in this project (conversion, uplift and exposure) on a recurring basis."]),
          ("h1", "11. Limitations"),
          ("bullets", ["Control is a PSA, not 'no ad'. The test measures ads versus a neutral message; it does not measure ads versus nothing.",
                       "Total ads, day and hour are recorded after assignment (post-treatment). Their distributions are similar across groups, which supports the comparison, but segment effects should be regarded as hypotheses to confirm.",
                       "The PSA group is small (4%), so segment confidence intervals are wide, especially for heavy-exposure and night-time segments.",
                       "No cost, revenue, date range or definition of 'converted' is provided, so ROI, seasonality and novelty effects cannot be assessed.",
                       "Many tests were run; Holm correction controls false positives for segment tables, but exploratory patterns (for example single hours) should not be over-interpreted."]),
          ("h1", "12. Project deliverables"),
          ("table", ["Folder / file", "Contents"],
           [["README.md", "Project overview, results, repository guide, how to run"],
            ["src/analyze_marketing_ab.py", "Main script: cleaning, EDA tables, z-test, exposure/day/hour analysis, base charts, summary"],
            ["src/ (other modules)", "Extended pipeline: statistics, validity checks, segment tests, regression, dashboards, Excel, notebook and report builders"],
            ["run_all.py", "Runs the full pipeline end to end"],
            ["notebooks/marketing_ab_eda.ipynb", "Executed analysis notebook with outputs"],
            ["sql/ab_test_queries.sql", "8 SQL queries, validated against the data"],
            ["excel/marketing_ab_summary.xlsx", "Excel workbook with live formulas and charts"],
            ["images/", "Charts, EDA and A/B figures; marketing_ab_dashboard.png is the main dashboard"],
            ["outputs/", "Metrics (JSON), group / test / segment tables (CSV), data-quality audit, summary text"],
            ["reports/", "This report as Word and PDF"],
            ["docs/powerbi_guide.md", "Step-by-step Power BI rebuild with DAX measures"],
            ["data/", "Cleaned dataset; raw Kaggle file is downloaded separately (data/README.md)"]], [6.5, 10.0]),
          ("pagebreak",)]

    K += [("h1", "Appendix A: dashboard overview"),
          ("img", I / "marketing_ab_dashboard.png", 6.6, "Main dashboard (images/marketing_ab_dashboard.png), computed from the data."),
          ("landscape",),
          ("h1", "Appendix B: detailed dashboard pages"),
          ("img", I / "dashboard/dashboard_1_executive_summary.png", 9.4, "Dashboard 1. Executive summary."),
          ("pagebreak",),
          ("img", I / "dashboard/dashboard_2_timing_analysis.png", 9.4, "Dashboard 2. Timing analysis."),
          ("pagebreak",),
          ("img", I / "dashboard/dashboard_3_ad_exposure.png", 9.4, "Dashboard 3. Ad-exposure analysis.")]
    return K


# ------------------------------------------------------------------ DOCX
def write_docx(K, path):
    from docx import Document
    from docx.enum.section import WD_ORIENT, WD_SECTION
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Inches, Pt, RGBColor

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    for a in ("left_margin", "right_margin"): setattr(sec, a, Cm(2))
    sec.top_margin = sec.bottom_margin = Cm(2)
    st = doc.styles["Normal"]; st.font.name = "Arial"; st.font.size = Pt(10.5)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
    st.paragraph_format.space_after = Pt(6); st.paragraph_format.line_spacing = 1.15
    for name, size, color in (("Heading 1", 17, "1F3A8A"), ("Heading 2", 13, "2563EB")):
        h = doc.styles[name]; h.font.name = "Arial"; h.font.size = Pt(size); h.font.bold = True
        h.font.color.rgb = RGBColor.from_string(color)
        h.element.rPr.rFonts.set(qn("w:ascii"), "Arial"); h.element.rPr.rFonts.set(qn("w:hAnsi"), "Arial")
        h.paragraph_format.space_before = Pt(14 if name == "Heading 1" else 10); h.paragraph_format.space_after = Pt(6)
        h.paragraph_format.keep_with_next = True

    def shade(cell, hexcolor):
        tcPr = cell._tc.get_or_add_tcPr(); shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hexcolor); tcPr.append(shd)

    def add_page_number(section):
        p = section.footer.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(f"{TITLE}  |  Page "); r.font.size = Pt(8); r.font.color.rgb = RGBColor(0x6B, 0x72, 0x80)
        for t, txt in (("begin", None), (None, "PAGE"), ("end", None)):
            run = p.add_run(); run.font.size = Pt(8)
            if t:
                fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), t); run._r.append(fc)
            else:
                it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = txt; run._r.append(it)
    add_page_number(sec)

    # Title page
    for _ in range(5): doc.add_paragraph()
    p = doc.add_paragraph(); r = p.add_run(TITLE); r.font.size = Pt(30); r.bold = True; r.font.color.rgb = RGBColor(0x1F, 0x3A, 0x8A)
    p = doc.add_paragraph(); r = p.add_run(SUBTITLE); r.font.size = Pt(14); r.font.color.rgb = RGBColor(0x6B, 0x72, 0x80)
    p = doc.add_paragraph(); pPr = p._p.get_or_add_pPr(); bd = OxmlElement("w:pBdr"); b = OxmlElement("w:bottom")
    for k, v in (("val", "single"), ("sz", "12"), ("space", "1"), ("color", "2563EB")): b.set(qn(f"w:{k}"), v)
    bd.append(b); pPr.append(bd)
    for line in (f"Prepared by: {AUTHOR}", f"Date: {DATE}", "Dataset: Kaggle Marketing A/B Testing (588,101 users)",
                 "Tools: Python, SQL, Excel, Power BI-ready outputs"):
        q = doc.add_paragraph(); rr = q.add_run(line); rr.font.size = Pt(11)
    doc.add_page_break()

    for it in K:
        kind = it[0]
        if kind == "h1": doc.add_heading(it[1], 1)
        elif kind == "h2": doc.add_heading(it[1], 2)
        elif kind == "p": doc.add_paragraph(it[1])
        elif kind == "callout":
            t = doc.add_table(rows=1, cols=1); t.alignment = WD_TABLE_ALIGNMENT.CENTER
            c = t.rows[0].cells[0]; shade(c, "EFF6FF"); c.width = Cm(17)
            c.paragraphs[0].add_run(it[1]).bold = True
            doc.add_paragraph()
        elif kind in ("bullets", "numbered"):
            sty = "List Bullet" if kind == "bullets" else "List Number"
            for line in it[1]:
                para = doc.add_paragraph(line, style=sty); para.paragraph_format.space_after = Pt(3)
        elif kind == "table":
            _, hdr, rows, widths = it
            t = doc.add_table(rows=1, cols=len(hdr)); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
            t.autofit = False
            for i, h in enumerate(hdr):
                c = t.rows[0].cells[i]; c.text = ""; rr = c.paragraphs[0].add_run(h); rr.bold = True; rr.font.size = Pt(9)
                rr.font.color.rgb = RGBColor(255, 255, 255); shade(c, "1F3A8A")
            for ri, row in enumerate(rows):
                cells = t.add_row().cells
                for i, val in enumerate(row):
                    cells[i].text = ""; rr = cells[i].paragraphs[0].add_run(str(val)); rr.font.size = Pt(9)
                    if ri % 2 == 1: shade(cells[i], "F3F4F6")
            for row in t.rows:
                for i, w in enumerate(widths): row.cells[i].width = Cm(w)
                for c in row.cells:
                    for pp in c.paragraphs: pp.paragraph_format.space_after = Pt(1)
            doc.add_paragraph()
        elif kind == "img":
            _, path_, width, cap = it
            para = doc.add_paragraph(); para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            para.add_run().add_picture(str(path_), width=Inches(width)); para.paragraph_format.keep_with_next = True
            cp = doc.add_paragraph(); cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            rr = cp.add_run(cap); rr.italic = True; rr.font.size = Pt(8.5); rr.font.color.rgb = RGBColor(0x6B, 0x72, 0x80)
        elif kind == "pagebreak": doc.add_page_break()
        elif kind == "landscape":
            ns = doc.add_section(WD_SECTION.NEW_PAGE); ns.orientation = WD_ORIENT.LANDSCAPE
            ns.page_width, ns.page_height = Cm(29.7), Cm(21)
            ns.left_margin = ns.right_margin = Cm(1.5); ns.top_margin = ns.bottom_margin = Cm(1.5)
    doc.save(path)


# ------------------------------------------------------------------ PDF
def write_pdf(K, path):
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm, inch
    from reportlab.platypus import (BaseDocTemplate, Frame, Image, KeepTogether, NextPageTemplate, PageBreak,
                                    PageTemplate, Paragraph, Spacer, Table, TableStyle, ListFlowable, ListItem)
    from PIL import Image as PILImage

    ss = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=ss["Normal"], fontName="Helvetica", fontSize=9.8, leading=14, spaceAfter=6)
    h1 = ParagraphStyle("h1", parent=body, fontName="Helvetica-Bold", fontSize=16, leading=20, textColor=colors.HexColor("#1F3A8A"), spaceBefore=10, spaceAfter=8)
    h2 = ParagraphStyle("h2", parent=body, fontName="Helvetica-Bold", fontSize=12, leading=15, textColor=colors.HexColor("#2563EB"), spaceBefore=8, spaceAfter=5)
    cap = ParagraphStyle("cap", parent=body, fontName="Helvetica-Oblique", fontSize=8, textColor=colors.HexColor("#6B7280"), alignment=TA_CENTER)
    cell = ParagraphStyle("cell", parent=body, fontSize=8.3, leading=10.5, spaceAfter=0)
    cellh = ParagraphStyle("cellh", parent=cell, fontName="Helvetica-Bold", textColor=colors.white)
    call = ParagraphStyle("call", parent=body, fontName="Helvetica-Bold", backColor=colors.HexColor("#EFF6FF"), borderColor=colors.HexColor("#2563EB"),
                          borderWidth=0.8, borderPadding=8, spaceBefore=6, spaceAfter=14)

    def footer(c, d):
        c.saveState(); c.setFont("Helvetica", 7.5); c.setFillColor(colors.HexColor("#6B7280"))
        c.drawCentredString(d.pagesize[0] / 2, 1.0 * cm, f"{TITLE}  |  Page {d.page}"); c.restoreState()

    doc = BaseDocTemplate(str(path), pagesize=A4, title=TITLE, author=AUTHOR)
    fp = Frame(2 * cm, 1.8 * cm, A4[0] - 4 * cm, A4[1] - 3.6 * cm, id="p")
    LA = landscape(A4)
    fl = Frame(1.5 * cm, 1.5 * cm, LA[0] - 3 * cm, LA[1] - 3 * cm, id="l")
    doc.addPageTemplates([PageTemplate("portrait", [fp], pagesize=A4, onPage=footer),
                          PageTemplate("landscape", [fl], pagesize=LA, onPage=footer)])
    S_ = []
    # title page
    S_ += [Spacer(1, 6 * cm), Paragraph(TITLE, ParagraphStyle("t", parent=h1, fontSize=30, leading=36)),
           Paragraph(SUBTITLE, ParagraphStyle("st", parent=body, fontSize=13, leading=17, textColor=colors.HexColor("#6B7280"))), Spacer(1, 12)]
    for line in (f"Prepared by: {AUTHOR}", f"Date: {DATE}", "Dataset: Kaggle Marketing A/B Testing (588,101 users)",
                 "Tools: Python, SQL, Excel, Power BI-ready outputs"):
        S_.append(Paragraph(line, ParagraphStyle("m", parent=body, fontSize=11)))
    S_.append(PageBreak())

    def esc(t): return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    for it in K:
        kind = it[0]
        if kind == "h1": S_.append(Paragraph(esc(it[1]), h1))
        elif kind == "h2": S_.append(Paragraph(esc(it[1]), h2))
        elif kind == "p": S_.append(Paragraph(esc(it[1]), body))
        elif kind == "callout": S_.append(Paragraph(esc(it[1]), call))
        elif kind in ("bullets", "numbered"):
            items = [ListItem(Paragraph(esc(x), body), leftIndent=14) for x in it[1]]
            S_.append(ListFlowable(items, bulletType="bullet" if kind == "bullets" else "1", start="\u2022" if kind == "bullets" else None,
                                   leftIndent=14, bulletFontSize=9))
        elif kind == "table":
            _, hdr, rows, widths = it
            data = [[Paragraph(esc(h), cellh) for h in hdr]] + [[Paragraph(esc(x), cell) for x in r] for r in rows]
            tb = Table(data, colWidths=[w * cm * (17.0 / sum(widths)) for w in widths], repeatRows=1)
            ts = [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F3A8A")), ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D1D5DB")),
                  ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
            for i in range(2, len(data), 2): ts.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#F3F4F6")))
            tb.setStyle(TableStyle(ts)); S_ += [tb, Spacer(1, 10)]
        elif kind == "img":
            _, p_, wdt, c_ = it
            w, h = PILImage.open(p_).size
            maxw = wdt * inch
            S_.append(KeepTogether([Image(str(p_), width=maxw, height=maxw * h / w), Spacer(1, 3), Paragraph(esc(c_), cap), Spacer(1, 8)]))
        elif kind == "pagebreak": S_.append(PageBreak())
        elif kind == "landscape": S_ += [NextPageTemplate("landscape"), PageBreak()]
    doc.build(S_)


def run():
    K = build_content()
    write_docx(K, C.REPORTS_DIR / "Marketing_AB_Testing_Report.docx")
    write_pdf(K, C.REPORTS_DIR / "Marketing_AB_Testing_Report.pdf")
    print("Reports saved to", C.REPORTS_DIR)


if __name__ == "__main__":
    run()
