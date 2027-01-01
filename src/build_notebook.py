"""Build notebooks/marketing_ab_eda.ipynb, executing each cell and embedding outputs.
(Lets the notebook be generated without a Jupyter install. Open it normally in Jupyter/VS Code/GitHub.)"""
import ast, base64, contextlib, io, json, traceback
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src import config as C

MD, CODE = "markdown", "code"
CELLS = [
(MD, """# Marketing A/B Test Analysis
**Question:** Does showing users the real ad (treatment) increase conversion versus a Public Service Announcement (PSA, control)?

**Data:** 588,101 users - `test group` (ad / psa), `converted`, `total ads`, `most ads day`, `most ads hour`.

**Plan:** 1) clean & validate -> 2) EDA -> 3) A/B significance test -> 4) validity checks -> 5) segments -> 6) regression -> 7) recommendations."""),
(CODE, """import numpy as np, pandas as pd, matplotlib.pyplot as plt
from scipy import stats
from src import config as C, data_prep, stats_utils as S
C.apply_style()
raw = data_prep.load_raw()
raw.head()"""),
(MD, "## 1. Data cleaning and validation"),
(CODE, """df, dq = data_prep.clean(raw)
print({k: v for k, v in dq.items() if k not in ('raw_columns', 'clean_columns')})
df.head()"""),
(MD, "No missing values, duplicates or invalid values. `total_ads` is heavily right-skewed; outliers are real heavy users so they are **kept** (analysed on a log scale / with non-parametric tests)."),
(CODE, """df.describe(include='all').T"""),
(MD, "## 2. Exploratory data analysis"),
(CODE, """g = df.groupby('test_group').agg(users=('user_id','count'), conversions=('converted','sum'),
                                   conv_rate=('converted','mean'), mean_ads=('total_ads','mean'), median_ads=('total_ads','median'))
g['share_of_users'] = g.users / g.users.sum()
g"""),
(CODE, """fig, ax = plt.subplots(1, 2, figsize=(12, 4))
bins = np.logspace(0, np.log10(df.total_ads.max()), 50)
for grp, col in (('ad', C.C_AD), ('psa', C.C_PSA)):
    ax[0].hist(df[df.test_group == grp].total_ads, bins=bins, alpha=.65, color=col, label=grp, density=True)
ax[0].set_xscale('log'); ax[0].set_title('Ads seen (log scale)'); ax[0].legend()
df.groupby('converted').total_ads.mean().rename({0: 'Not converted', 1: 'Converted'}).plot.bar(ax=ax[1], color=[C.C_GREY, C.C_GOOD], rot=0)
ax[1].set_title('Average ads seen'); plt.tight_layout(); plt.show()"""),
(CODE, """by_bucket = df.groupby(['ad_bucket', 'test_group'], observed=True).converted.mean().unstack() * 100
by_bucket.round(2)"""),
(CODE, """by_bucket.plot.bar(figsize=(9, 4), color=[C.C_AD, C.C_PSA], rot=0)
plt.ylabel('Conversion rate (%)'); plt.title('Conversion rate rises steeply with ads seen'); plt.show()"""),
(CODE, """fig, ax = plt.subplots(1, 2, figsize=(13, 4))
d = df.groupby(['most_ads_day', 'test_group'], observed=True).converted.mean().unstack() * 100
d.plot.bar(ax=ax[0], color=[C.C_AD, C.C_PSA], rot=30); ax[0].set_title('Conversion % by day')
h = df.groupby(['most_ads_hour', 'test_group']).converted.mean().unstack() * 100
h.plot(ax=ax[1], color=[C.C_AD, C.C_PSA], marker='o'); ax[1].set_title('Conversion % by hour')
plt.tight_layout(); plt.show()"""),
(MD, "## 3. Primary A/B test (two-proportion z-test)\nH0: conversion(ad) = conversion(psa). H1: they differ (two-sided, alpha = 0.05)."),
(CODE, """x1, n1 = df[df.test_group=='ad'].converted.sum(), (df.test_group=='ad').sum()
x2, n2 = df[df.test_group=='psa'].converted.sum(), (df.test_group=='psa').sum()
r = S.two_prop_test(x1, n1, x2, n2)
print(f"Ad CR  : {r['p_treat']:.4%}  ({x1:,}/{n1:,})")
print(f"PSA CR : {r['p_ctrl']:.4%}  ({x2:,}/{n2:,})")
print(f"Uplift : {r['diff']*100:.3f} pp   95% CI [{r['diff_ci_low']*100:.3f}, {r['diff_ci_high']*100:.3f}]")
print(f"Relative lift: {r['rel_lift']:.1%}   95% CI [{r['rel_lift_ci_low']:.1%}, {r['rel_lift_ci_high']:.1%}]")
print(f"z = {r['z']:.3f}, p = {r['p_value']:.2e}")
chi2, p, *_ = stats.chi2_contingency(pd.crosstab(df.test_group, df.converted), correction=False)
print(f"Chi-square cross-check: chi2 = {chi2:.2f}, p = {p:.2e}")
print(f"Cohen's h = {S.cohens_h(r['p_treat'], r['p_ctrl']):.3f}  | incremental conversions = {r['diff']*n1:,.0f}")"""),
(CODE, """bay = S.bayesian_ab(x1, n1, x2, n2)
print(f"P(Ad better than PSA) = {bay['prob_treat_better']:.4f}")
print(f"Expected relative lift = {bay['expected_rel_lift']:.1%}, 95% credible [{bay['lift_cred_low']:.1%}, {bay['lift_cred_high']:.1%}]")"""),
(MD, "**Result:** the ad group converts significantly better. Both frequentist and Bayesian views agree."),
(MD, "## 4. Validity checks\nThe split should match the design, and groups should look alike on pre-existing traits."),
(CODE, """exp = np.array([.96, .04]) * len(df)
print('Split ad/psa:', n1/len(df), n2/len(df), '| chi-square vs 96/4 design p =', stats.chisquare([n1, n2], exp).pvalue)
ct = pd.crosstab(df.test_group, df.most_ads_day); chi = stats.chi2_contingency(ct)[0]
print('Day mix  Cramer V =', round(np.sqrt(chi/ct.values.sum()/1), 4))
ct = pd.crosstab(df.test_group, df.most_ads_hour); chi = stats.chi2_contingency(ct)[0]
print('Hour mix Cramer V =', round(np.sqrt(chi/ct.values.sum()/1), 4))
a, p_ = df[df.test_group=='ad'].total_ads, df[df.test_group=='psa'].total_ads
print('Ads-seen mean:', a.mean().round(2), p_.mean().round(2), '| medians', a.median(), p_.median())"""),
(MD, "Differences in day/hour mix are statistically significant (huge n) but **tiny** (Cramer's V ~ 0.02). Sensitivity check: re-weight PSA to the Ad group's day x hour mix."),
(CODE, """cell = df.groupby(['most_ads_day', 'most_ads_hour'], observed=True)
w_ad = cell.apply(lambda s: (s.test_group=='ad').sum(), include_groups=False)
cr_psa = cell.apply(lambda s: s[s.test_group=='psa'].converted.mean(), include_groups=False).fillna(0)
adj = (w_ad / w_ad.sum() * cr_psa).sum()
print(f'PSA CR raw = {r["p_ctrl"]:.4%}, re-weighted = {adj:.4%}  -> lift {r["p_treat"]/adj-1:.1%} (vs {r["rel_lift"]:.1%})')"""),
(MD, "## 5. Segment analysis (Holm-corrected for multiple comparisons)"),
(CODE, """from src.ab_test import segment_table
seg_day = segment_table(df, 'most_ads_day')
seg_day[['most_ads_day','cr_ad','cr_psa','abs_diff','rel_lift','p_value','p_holm','significant_holm']].round(4)"""),
(CODE, """seg_bucket = segment_table(df, 'ad_bucket')
seg_bucket[['ad_bucket','n_ad','n_psa','cr_ad','cr_psa','abs_diff','p_holm','significant_holm']].round(4)"""),
(CODE, """seg_dp = segment_table(df, 'daypart')
seg_dp[['daypart','cr_ad','cr_psa','abs_diff','rel_lift','p_holm','significant_holm']].round(4)"""),
(MD, "**Takeaways:** significant uplift on Mon, Tue, Wed, Fri, Sat; not on Thu/Sun. Uplift is concentrated among users who saw **21 or more ads**; with 20 or fewer ads, Ad and PSA are indistinguishable."),
(MD, "## 6. Logistic regression (adjusting for exposure and timing)"),
(CODE, """d = df.copy()
d['log_ads_c'] = d.log_total_ads - d.log_total_ads.mean()
d['interaction'] = d.is_treatment * d.log_ads_c
dp = pd.get_dummies(d.daypart, prefix='dp').drop(columns='dp_Morning (6-11)').astype(int)
X = pd.concat([d[['is_treatment','log_ads_c','is_weekend','interaction']], dp], axis=1)
rows, ll, phat = S.logit_fit(np.column_stack([np.ones(len(X)), X.values]), d.converted.values, ['intercept'] + list(X.columns))
res = pd.DataFrame(rows)[['term','odds_ratio','or_ci_low','or_ci_high','p_value']].round(4)
print('AUC =', round(S.auc_score(d.converted.values, phat), 3)); res"""),
(MD, """Odds ratios: more ads seen is by far the strongest predictor; weekend and night-time reduce conversion odds. The significant **ad x log(ads)** interaction (OR > 1) confirms the ad effect grows with exposure.

## 7. Recommendations
1. **Keep running the ad campaign** - ~+0.77 pp / +43% relative, ~30% of ad-group conversions are incremental.
2. **Prioritise reaching engaged / high-frequency users** and run a **frequency-cap test**, because the benefit appears only at 21+ exposures.
3. **Focus spend on Mon-Wed**; investigate why Thu/Sun show no significant lift.
4. **Caveat:** exposure, day and hour are measured after assignment - treat segment results as hypotheses to confirm with new experiments."""),
]


def _png_outputs():
    outs = []
    for n in plt.get_fignums():
        buf = io.BytesIO()
        plt.figure(n).savefig(buf, format="png", dpi=110, bbox_inches="tight")
        outs.append({"output_type": "display_data", "metadata": {},
                     "data": {"image/png": base64.b64encode(buf.getvalue()).decode(), "text/plain": "<Figure>"}})
    plt.close("all")
    return outs


def run():
    ns, nb_cells, count = {}, [], 0
    for kind, src in CELLS:
        if kind == MD:
            nb_cells.append({"cell_type": "markdown", "metadata": {}, "source": src.splitlines(True)})
            continue
        count += 1
        buf = io.StringIO()
        outputs = []
        plt.show = lambda *a, **k: None
        with contextlib.redirect_stdout(buf):
            try:
                tree = ast.parse(src)
                val = None
                if tree.body and isinstance(tree.body[-1], ast.Expr):
                    last = tree.body.pop()
                    exec(compile(tree, "<cell>", "exec"), ns)
                    v = eval(compile(ast.Expression(last.value), "<cell>", "eval"), ns)
                    val = v if v is not None else None
                else:
                    exec(compile(tree, "<cell>", "exec"), ns)
            except Exception:
                val = None
                outputs.append({"output_type": "error", "ename": "Error", "evalue": "", "traceback": traceback.format_exc().splitlines()})
        if buf.getvalue():
            outputs.insert(0, {"output_type": "stream", "name": "stdout", "text": buf.getvalue().splitlines(True)})
        if val is not None:
            html = val.to_html() if hasattr(val, "to_html") else None
            data = {"text/plain": str(val)}
            if html:
                data["text/html"] = html
            outputs.append({"output_type": "execute_result", "execution_count": count, "metadata": {}, "data": data})
        outputs += _png_outputs()
        nb_cells.append({"cell_type": "code", "execution_count": count, "metadata": {}, "outputs": outputs,
                         "source": src.splitlines(True)})
    nb = {"cells": nb_cells, "nbformat": 4, "nbformat_minor": 5,
          "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                       "language_info": {"name": "python"}}}
    out = C.NOTEBOOK_DIR / "marketing_ab_eda.ipynb"
    out.write_text(json.dumps(nb, indent=1))
    errs = sum(1 for c in nb_cells for o in c.get("outputs", []) if o["output_type"] == "error")
    print(f"Notebook saved: {out}  ({count} code cells, {errs} errors)")
    return errs


if __name__ == "__main__":
    run()
