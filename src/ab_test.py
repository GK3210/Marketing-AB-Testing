"""A/B test analysis: primary test, validity checks, segments, regression, Bayesian view."""
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats
from src import config as C
from src import stats_utils as S
from src.data_prep import load_clean


def _counts(df):
    a, p = df[df.test_group == "ad"], df[df.test_group == "psa"]
    return int(a.converted.sum()), len(a), int(p.converted.sum()), len(p)


def segment_table(df, by):
    rows = []
    for key, sub in df.groupby(by, observed=True):
        x1, n1, x2, n2 = _counts(sub)
        if n1 == 0 or n2 == 0:
            continue
        r = S.two_prop_test(x1, n1, x2, n2)
        rows.append({by: str(key), "n_ad": n1, "n_psa": n2, "conv_ad": x1, "conv_psa": x2,
                     "cr_ad": r["p_treat"], "cr_psa": r["p_ctrl"], "abs_diff": r["diff"],
                     "diff_ci_low": r["diff_ci_low"], "diff_ci_high": r["diff_ci_high"],
                     "rel_lift": r["rel_lift"], "p_value": r["p_value"]})
    t = pd.DataFrame(rows)
    t["p_holm"] = S.holm_adjust(t["p_value"].values)
    t["significant_holm"] = t["p_holm"] < C.ALPHA
    return t


def primary_test(df):
    x1, n1, x2, n2 = _counts(df)
    r = S.two_prop_test(x1, n1, x2, n2)
    chi2, chi_p, _, _ = stats.chi2_contingency(pd.crosstab(df.test_group, df.converted), correction=False)
    w_ad = S.wilson_ci(x1, n1)
    w_psa = S.wilson_ci(x2, n2)
    bay = S.bayesian_ab(x1, n1, x2, n2, seed=C.SEED)
    incremental = (r["p_treat"] - r["p_ctrl"]) * n1
    res = {
        "n_total": n1 + n2, "n_ad": n1, "n_psa": n2, "share_ad": n1 / (n1 + n2),
        "conversions_ad": x1, "conversions_psa": x2, "conversions_total": x1 + x2,
        "cr_ad": r["p_treat"], "cr_psa": r["p_ctrl"], "cr_overall": (x1 + x2) / (n1 + n2),
        "cr_ad_ci": list(w_ad), "cr_psa_ci": list(w_psa),
        "abs_diff": r["diff"], "abs_diff_ci": [r["diff_ci_low"], r["diff_ci_high"]],
        "rel_lift": r["rel_lift"], "rel_lift_ci": [r["rel_lift_ci_low"], r["rel_lift_ci_high"]],
        "risk_ratio": r["risk_ratio"], "z": r["z"], "p_value": r["p_value"],
        "chi2": chi2, "chi2_p": chi_p, "cohens_h": S.cohens_h(r["p_treat"], r["p_ctrl"]),
        "achieved_power": S.achieved_power(r["p_treat"], n1, r["p_ctrl"], n2),
        "mde_abs_80pct": S.min_detectable_effect(n1, n2, r["p_ctrl"]),
        "n_per_group_for_observed": S.sample_size_per_group(r["p_ctrl"], abs(r["diff"])),
        "incremental_conversions": incremental,
        "incremental_share_of_ad_conversions": incremental / x1,
        "number_needed_to_reach": 1 / r["diff"],
        "bayes_prob_ad_better": bay["prob_treat_better"], "bayes_expected_lift": bay["expected_rel_lift"],
        "bayes_lift_cred": [bay["lift_cred_low"], bay["lift_cred_high"]],
        "significant": bool(r["p_value"] < C.ALPHA),
    }
    return res, bay


def validity_checks(df, res):
    out = {}
    # Sample ratio: observed split vs. a 96/4 allocation
    exp = np.array([0.96, 0.04]) * len(df)
    obs = np.array([res["n_ad"], res["n_psa"]])
    chi, p = stats.chisquare(obs, exp)
    out["split_ad_pct"] = res["share_ad"]
    out["srm_vs_96_4_p"] = float(p)
    # Balance of covariates between groups
    a, p_ = df[df.test_group == "ad"], df[df.test_group == "psa"]
    mw = stats.mannwhitneyu(a.total_ads, p_.total_ads)
    out["total_ads_mean_ad"] = float(a.total_ads.mean())
    out["total_ads_mean_psa"] = float(p_.total_ads.mean())
    out["total_ads_median_ad"] = float(a.total_ads.median())
    out["total_ads_median_psa"] = float(p_.total_ads.median())
    out["total_ads_mannwhitney_p"] = float(mw.pvalue)
    out["total_ads_cles"] = float(mw.statistic / (len(a) * len(p_)))  # prob. random ad-user sees more ads than random PSA-user
    for col, key in (("most_ads_day", "day"), ("most_ads_hour", "hour")):
        ct = pd.crosstab(df.test_group, df[col])
        chi, pv = stats.chi2_contingency(ct)[:2]
        out[f"{key}_chi2_p"] = float(pv)
        out[f"{key}_cramers_v"] = float(np.sqrt(chi / ct.values.sum() / (min(ct.shape) - 1)))
    # Sensitivity: re-weight PSA conversion to the Ad group's day x hour mix
    cell = df.groupby(["most_ads_day", "most_ads_hour"], observed=True)
    w_ad = cell.apply(lambda s: (s.test_group == "ad").sum(), include_groups=False)
    cr_psa = cell.apply(lambda s: s[s.test_group == "psa"].converted.mean(), include_groups=False).fillna(0)
    out["psa_cr_reweighted"] = float((w_ad / w_ad.sum() * cr_psa).sum())
    out["rel_lift_reweighted"] = float(res["cr_ad"] / out["psa_cr_reweighted"] - 1)
    return out


def regression(df):
    d = df.copy()
    d["log_ads_c"] = d.log_total_ads - d.log_total_ads.mean()
    d["interaction"] = d.is_treatment * d.log_ads_c
    dp = pd.get_dummies(d.daypart, prefix="dp").drop(columns="dp_Morning (6-11)").astype(int)
    base = pd.concat([d[["is_treatment", "log_ads_c", "is_weekend"]], dp], axis=1)
    out = {}
    for name, X in {"model_a_main_effects": base,
                    "model_b_with_interaction": pd.concat([base, d[["interaction"]]], axis=1)}.items():
        Xm = np.column_stack([np.ones(len(X)), X.values])
        names = ["intercept"] + list(X.columns)
        rows, ll, phat = S.logit_fit(Xm, d.converted.values, names)
        out[name] = {"coefficients": rows, "log_likelihood": ll,
                     "auc": S.auc_score(d.converted.values, phat)}
    return out


def make_figures(df, res, bay, seg_day, seg_bucket, seg_hour, seg_daypart):
    C.apply_style()
    # 1 conversion rate with CI
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    vals = [res["cr_ad"] * 100, res["cr_psa"] * 100]
    cis = [res["cr_ad_ci"], res["cr_psa_ci"]]
    err = [[v - c[0] * 100 for v, c in zip(vals, cis)], [c[1] * 100 - v for v, c in zip(vals, cis)]]
    bars = ax.bar(["Ad (Treatment)", "PSA (Control)"], vals, color=[C.C_AD, C.C_PSA], width=0.55, yerr=err,
                  capsize=6, ecolor=C.C_DARK)
    for b, v, c in zip(bars, vals, cis):
        ax.text(b.get_x() + b.get_width() / 2, c[1] * 100 + 0.1, f"{v:.2f}%", ha="center", fontweight="bold")
    ax.set_ylabel("Conversion rate (%)")
    ax.set_title(f"Conversion rate by group (95% CI)\nLift +{res['rel_lift']*100:.1f}%  |  p = {res['p_value']:.1e}")
    ax.set_ylim(0, max(vals) * 1.3)
    fig.savefig(C.IMG_AB / "01_conversion_rate_ci.png"); plt.close(fig)

    # 2 posterior distributions
    fig, ax = plt.subplots(figsize=(7, 4.3))
    ax.hist(bay["samples_treat"] * 100, bins=60, alpha=0.75, color=C.C_AD, label="Ad", density=True)
    ax.hist(bay["samples_ctrl"] * 100, bins=60, alpha=0.75, color=C.C_PSA, label="PSA", density=True)
    ax.set_xlabel("Conversion rate (%)"); ax.set_yticks([])
    ax.set_title(f"Bayesian posteriors: P(Ad > PSA) = {bay['prob_treat_better']*100:.2f}%")
    ax.legend()
    fig.savefig(C.IMG_AB / "02_bayesian_posteriors.png"); plt.close(fig)

    # 3 forest plot of lift by segment
    def forest(ax, t, label_col, title):
        t = t.reset_index(drop=True)
        y = np.arange(len(t))[::-1]
        cols = [C.C_GOOD if s else C.C_GREY for s in t.significant_holm]
        for yi, (_, r), c in zip(y, t.iterrows(), cols):
            ax.plot([r.diff_ci_low * 100, r.diff_ci_high * 100], [yi, yi], color=c, lw=2)
            ax.scatter(r.abs_diff * 100, yi, color=c, s=45, zorder=3)
        ax.axvline(0, color=C.C_DARK, lw=1)
        ax.axvline(res["abs_diff"] * 100, color=C.C_AD, ls="--", lw=1, label="Overall uplift")
        ax.set_yticks(y); ax.set_yticklabels(t[label_col])
        ax.set_xlabel("Absolute uplift, Ad minus PSA (percentage points)")
        ax.set_title(title); ax.legend(loc="lower right")
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    forest(axes[0], seg_day, "most_ads_day", "Uplift by day (dark blue = significant after Holm)")
    forest(axes[1], seg_bucket, "ad_bucket", "Uplift by ad-exposure bucket")
    fig.tight_layout(); fig.savefig(C.IMG_AB / "03_uplift_forest_plots.png"); plt.close(fig)

    # 4 relative lift by exposure bucket
    fig, ax = plt.subplots(figsize=(8, 4.5))
    x = np.arange(len(seg_bucket)); w = 0.38
    ax.bar(x - w / 2, seg_bucket.cr_ad * 100, w, color=C.C_AD, label="Ad")
    ax.bar(x + w / 2, seg_bucket.cr_psa * 100, w, color=C.C_PSA, label="PSA")
    ax.set_xticks(x); ax.set_xticklabels(seg_bucket.ad_bucket)
    ax.set_xlabel("Total ads seen"); ax.set_ylabel("Conversion rate (%)")
    ax.set_title("Conversion rate by ad-exposure bucket"); ax.legend()
    fig.savefig(C.IMG_AB / "04_conversion_by_exposure_bucket.png"); plt.close(fig)

    # 5 uplift by hour
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.plot(seg_hour.most_ads_hour.astype(int), seg_hour.cr_ad * 100, color=C.C_AD, marker="o", label="Ad")
    ax.plot(seg_hour.most_ads_hour.astype(int), seg_hour.cr_psa * 100, color=C.C_PSA, marker="o", label="PSA")
    ax.set_xticks(range(0, 24)); ax.set_xlabel("Hour of day with most ads"); ax.set_ylabel("Conversion rate (%)")
    ax.set_title("Conversion rate by peak ad hour"); ax.legend()
    fig.savefig(C.IMG_AB / "05_conversion_by_hour.png"); plt.close(fig)


def run():
    df = load_clean()
    res, bay = primary_test(df)
    res["validity"] = validity_checks(df, res)
    seg_day = segment_table(df, "most_ads_day")
    seg_hour = segment_table(df, "most_ads_hour")
    seg_daypart = segment_table(df, "daypart")
    seg_bucket = segment_table(df, "ad_bucket")
    seg_weekend = segment_table(df.assign(day_type=np.where(df.is_weekend == 1, "Weekend", "Weekday")), "day_type")
    for name, t in {"segment_day": seg_day, "segment_hour": seg_hour, "segment_daypart": seg_daypart,
                    "segment_ad_bucket": seg_bucket, "segment_weekend": seg_weekend}.items():
        t.to_csv(C.TABLES_DIR / f"{name}.csv", index=False)
    res["regression"] = regression(df)

    # converters vs non-converters (ads seen)
    conv = df.groupby("converted").total_ads.agg(["count", "mean", "median"]).reset_index()
    conv.to_csv(C.TABLES_DIR / "ads_seen_by_conversion.csv", index=False)
    res["ads_seen_converted_mean"] = float(df[df.converted == 1].total_ads.mean())
    res["ads_seen_nonconverted_mean"] = float(df[df.converted == 0].total_ads.mean())
    res["ads_seen_converted_median"] = float(df[df.converted == 1].total_ads.median())
    res["ads_seen_nonconverted_median"] = float(df[df.converted == 0].total_ads.median())

    # Best / worst segments (for narrative)
    sd = seg_day.sort_values("abs_diff", ascending=False)
    res["best_days"] = sd.head(2).most_ads_day.tolist()
    res["worst_days"] = sd.tail(2).most_ads_day.tolist()
    res["days_significant"] = seg_day[seg_day.significant_holm].most_ads_day.tolist()
    res["days_not_significant"] = seg_day[~seg_day.significant_holm].most_ads_day.tolist()
    res["buckets_significant"] = seg_bucket[seg_bucket.significant_holm].ad_bucket.tolist()
    res["hours_significant"] = [int(h) for h in seg_hour[seg_hour.significant_holm].most_ads_hour]
    res["dayparts_significant"] = seg_daypart[seg_daypart.significant_holm].daypart.tolist()

    make_figures(df, res, bay, seg_day, seg_bucket, seg_hour, seg_daypart)

    def clean(o):
        if isinstance(o, dict):
            return {k: clean(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [clean(v) for v in o]
        if isinstance(o, (np.floating,)):
            return float(o)
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, (np.bool_,)):
            return bool(o)
        return o
    (C.RESULTS_DIR / "metrics.json").write_text(json.dumps(clean(res), indent=2))
    print("A/B test complete. Metrics saved to outputs/metrics.json")
    return res


if __name__ == "__main__":
    run()
