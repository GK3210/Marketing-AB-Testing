"""Static dashboard pages (PNG) built with matplotlib: executive, timing, ad-exposure."""
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from src import config as C
from src.data_prep import load_clean

W, H = 20, 11.25  # 16:9


def _metrics():
    return json.loads((C.RESULTS_DIR / "metrics.json").read_text())


def _kpi(fig, x, y, w, h, title, value, sub, color):
    ax = fig.add_axes([x, y, w, h]); ax.axis("off")
    ax.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0,rounding_size=0.06", fc="white", ec="#E5E7EB",
                                lw=1.5, transform=ax.transAxes))
    ax.add_patch(plt.Rectangle((0, 0.88), 1, 0.12, fc=color, transform=ax.transAxes, clip_on=True))
    ax.text(0.5, 0.66, title, ha="center", va="center", fontsize=11, color=C.C_GREY, transform=ax.transAxes)
    ax.text(0.5, 0.40, value, ha="center", va="center", fontsize=25, fontweight="bold", color=C.C_DARK, transform=ax.transAxes)
    ax.text(0.5, 0.13, sub, ha="center", va="center", fontsize=9.5, color=C.C_GREY, transform=ax.transAxes)


def _header(fig, title, subtitle):
    fig.patch.set_facecolor(C.C_BG)
    fig.text(0.03, 0.955, title, fontsize=24, fontweight="bold", color=C.C_DARK)
    fig.text(0.03, 0.922, subtitle, fontsize=12, color=C.C_GREY)


def _card_axes(fig, rect, title):
    ax = fig.add_axes(rect)
    ax.set_facecolor("white")
    ax.set_title(title, fontsize=12.5, pad=10)
    return ax


def page1_executive(df, m):
    fig = plt.figure(figsize=(W, H))
    _header(fig, "Marketing A/B Test - Executive Summary",
            f"Ad campaign vs PSA control  |  {m['n_total']:,} users  |  {m['n_ad']/m['n_total']*100:.0f}% / {m['n_psa']/m['n_total']*100:.0f}% split")
    k = [("USERS TESTED", f"{m['n_total']:,}", "ad 564.6k | psa 23.5k", C.C_GREY),
         ("AD CONVERSION", f"{m['cr_ad']*100:.2f}%", f"{m['conversions_ad']:,} conversions", C.C_AD),
         ("PSA CONVERSION", f"{m['cr_psa']*100:.2f}%", f"{m['conversions_psa']:,} conversions", C.C_PSA),
         ("ABSOLUTE UPLIFT", f"+{m['abs_diff']*100:.2f} pp", f"95% CI {m['abs_diff_ci'][0]*100:.2f} to {m['abs_diff_ci'][1]*100:.2f}", C.C_GOOD),
         ("RELATIVE LIFT", f"+{m['rel_lift']*100:.1f}%", f"95% CI {m['rel_lift_ci'][0]*100:.0f}% to {m['rel_lift_ci'][1]*100:.0f}%", C.C_GOOD),
         ("SIGNIFICANCE", f"p = {m['p_value']:.0e}", "z-test, two-sided, alpha 0.05", C.C_GOOD)]
    for i, (t, v, s, c) in enumerate(k):
        _kpi(fig, 0.03 + i * 0.1595, 0.77, 0.15, 0.13, t, v, s, c)

    ax = _card_axes(fig, [0.04, 0.38, 0.22, 0.31], "Conversion rate (95% CI)")
    vals = [m["cr_ad"] * 100, m["cr_psa"] * 100]
    cis = [m["cr_ad_ci"], m["cr_psa_ci"]]
    err = [[v - c[0] * 100 for v, c in zip(vals, cis)], [c[1] * 100 - v for v, c in zip(vals, cis)]]
    b = ax.bar(["Ad", "PSA"], vals, color=[C.C_AD, C.C_PSA], width=0.55, yerr=err, capsize=6)
    for r, v, c in zip(b, vals, cis):
        ax.text(r.get_x() + r.get_width() / 2, c[1] * 100 + 0.12, f"{v:.2f}%", ha="center", fontweight="bold")
    ax.set_ylim(0, 3.4)

    ax = _card_axes(fig, [0.31, 0.38, 0.27, 0.31], "Incremental impact of the ads")
    ad_c, inc = m["conversions_ad"], m["incremental_conversions"]
    ax.barh(["Ad-group conversions"], [ad_c - inc], color=C.C_GREY, label="Would convert anyway (baseline)")
    ax.barh(["Ad-group conversions"], [inc], left=[ad_c - inc], color=C.C_GOOD, label="Incremental (caused by ads)")
    ax.text((ad_c - inc) / 2, 0.08, f"{(ad_c-inc):,.0f}\nwould convert anyway", ha="center", va="center", color="white", fontweight="bold")
    ax.text(ad_c - inc / 2, 0.08, f"{inc:,.0f}\nincremental", ha="center", va="center", color="white", fontweight="bold")
    ax.set_xlabel(f"~{m['incremental_share_of_ad_conversions']*100:.0f}% of ad-group conversions are incremental")
    ax.set_yticks([]); ax.set_xlim(0, ad_c * 1.02)

    seg = pd.read_csv(C.TABLES_DIR / "segment_day.csv")
    ax = _card_axes(fig, [0.65, 0.38, 0.31, 0.31], "Uplift by day (pp, Ad minus PSA)")
    cols = [C.C_GOOD if s else C.C_GREY for s in seg.significant_holm]
    ax.bar([d[:3] for d in seg.most_ads_day], seg.abs_diff * 100,
           yerr=[(seg.abs_diff - seg.diff_ci_low) * 100, (seg.diff_ci_high - seg.abs_diff) * 100], color=cols, capsize=3)
    ax.axhline(m["abs_diff"] * 100, color=C.C_AD, ls="--", lw=1)
    ax.axhline(0, color=C.C_DARK, lw=0.8)
    ax.set_ylabel("pp")

    box = fig.add_axes([0.04, 0.04, 0.92, 0.27]); box.axis("off")
    box.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0,rounding_size=0.02", fc="white", ec="#E5E7EB", lw=1.5))
    box.text(0.015, 0.86, "KEY INSIGHTS", fontsize=13, fontweight="bold", color=C.C_AD, va="center")
    insights = [
        f"1. The ad campaign works: conversion is {m['cr_ad']*100:.2f}% vs {m['cr_psa']*100:.2f}% for PSA (+{m['rel_lift']*100:.0f}% relative), statistically significant and robust to a Bayesian check (P(ad better) > 99.99%).",
        f"2. About {m['incremental_share_of_ad_conversions']*100:.0f}% of ad-group conversions (~{inc:,.0f} users) are incremental - roughly 1 extra conversion per {m['number_needed_to_reach']:.0f} users reached.",
        f"3. Uplift is not uniform: significant on {', '.join(d[:3] for d in m['days_significant'])}; not significant on {', '.join(d[:3] for d in m['days_not_significant'])} (Holm-adjusted).",
        f"4. The effect concentrates among users who saw 21+ ads; with 20 or fewer ads, ads and PSA convert alike (see Ad Exposure page).",
        "5. Caveat: ad-exposure and timing fields are measured after assignment, so segment findings are descriptive and should be validated with a follow-up test.",
    ]
    for i, t in enumerate(insights):
        box.text(0.015, 0.68 - i * 0.15, t, fontsize=11, color=C.C_DARK, va="center")
    fig.savefig(C.IMG_DASH / "dashboard_1_executive_summary.png", facecolor=fig.get_facecolor()); plt.close(fig)


def page2_timing(df, m):
    fig = plt.figure(figsize=(W, H))
    _header(fig, "Timing Analysis - When do ads work best?", "Day of week and hour of day with the most ad exposure")
    seg_day = pd.read_csv(C.TABLES_DIR / "segment_day.csv")
    seg_hour = pd.read_csv(C.TABLES_DIR / "segment_hour.csv")
    seg_dp = pd.read_csv(C.TABLES_DIR / "segment_daypart.csv")
    best = seg_day.sort_values("abs_diff", ascending=False).iloc[0]
    worst = seg_day.sort_values("abs_diff").iloc[0]
    top_hour = seg_hour[seg_hour.n_psa >= 200].sort_values("cr_ad", ascending=False).iloc[0]
    aft = seg_dp.set_index("daypart")
    _kpi(fig, 0.03, 0.77, 0.225, 0.13, "BEST UPLIFT DAY", best.most_ads_day, f"+{best.abs_diff*100:.2f} pp ({best.rel_lift*100:+.0f}% rel.)", C.C_GOOD)
    _kpi(fig, 0.2675, 0.77, 0.225, 0.13, "WEAKEST UPLIFT DAY", worst.most_ads_day, f"+{worst.abs_diff*100:.2f} pp (p={worst.p_value:.2f})", C.C_BAD)
    _kpi(fig, 0.5, 0.77, 0.225, 0.13, "TOP AD-CONVERSION HOUR", f"{int(top_hour.most_ads_hour):02d}:00", f"{top_hour.cr_ad*100:.2f}% ad conversion", C.C_AD)
    bd = aft.cr_ad.idxmax(); wd = aft.cr_ad.idxmin()
    _kpi(fig, 0.7325, 0.77, 0.235, 0.13, "BEST DAYPART (AD CR)", bd.split(" (")[0], f"{aft.loc[bd,'cr_ad']*100:.2f}% vs {wd.split(' (')[0]} {aft.loc[wd,'cr_ad']*100:.2f}%", C.C_PSA)

    ax = _card_axes(fig, [0.04, 0.41, 0.44, 0.30], "Conversion rate by hour (peak ad hour)")
    ax.plot(seg_hour.most_ads_hour, seg_hour.cr_ad * 100, marker="o", color=C.C_AD, label="Ad")
    ax.plot(seg_hour.most_ads_hour, seg_hour.cr_psa * 100, marker="o", color=C.C_PSA, label="PSA")
    ax.set_xticks(range(0, 24, 2)); ax.legend(); ax.set_ylabel("%")

    ax = _card_axes(fig, [0.55, 0.41, 0.41, 0.30], "Conversion rate by day")
    x = np.arange(7)
    ax.bar(x - 0.2, seg_day.cr_ad * 100, 0.4, color=C.C_AD, label="Ad")
    ax.bar(x + 0.2, seg_day.cr_psa * 100, 0.4, color=C.C_PSA, label="PSA")
    ax.set_xticks(x); ax.set_xticklabels([d[:3] for d in seg_day.most_ads_day]); ax.legend(); ax.set_ylabel("%")

    ad = df[df.test_group == "ad"]
    hm = ad.pivot_table(index="most_ads_day", columns="most_ads_hour", values="converted", aggfunc="mean", observed=True) * 100
    ax = _card_axes(fig, [0.04, 0.05, 0.50, 0.27], "Ad-group conversion rate (%) - day x hour heatmap")
    im = ax.imshow(hm.values, aspect="auto", cmap="YlGnBu"); ax.grid(False)
    ax.set_yticks(range(7)); ax.set_yticklabels([d[:3] for d in hm.index])
    ax.set_xticks(range(0, 24, 2)); ax.set_xticklabels(range(0, 24, 2)); fig.colorbar(im, ax=ax, fraction=0.025)

    ax = _card_axes(fig, [0.67, 0.05, 0.29, 0.27], "Uplift by part of day (pp)")
    cols = [C.C_GOOD if s else C.C_GREY for s in seg_dp.significant_holm]
    ax.barh(seg_dp.daypart, seg_dp.abs_diff * 100, color=cols,
            xerr=[(seg_dp.abs_diff - seg_dp.diff_ci_low) * 100, (seg_dp.diff_ci_high - seg_dp.abs_diff) * 100], capsize=3)
    ax.axvline(0, color=C.C_DARK, lw=0.8); ax.invert_yaxis()
    fig.text(0.04, 0.012, "Note: night-time cells have few PSA users (n small), so hourly PSA rates are noisy - use daypart and day-level results for decisions.",
             fontsize=10, color=C.C_GREY)
    fig.savefig(C.IMG_DASH / "dashboard_2_timing_analysis.png", facecolor=fig.get_facecolor()); plt.close(fig)


def page3_exposure(df, m):
    fig = plt.figure(figsize=(W, H))
    _header(fig, "Ad Exposure Analysis - How many ads is enough?", "Conversion and uplift by number of ads seen")
    seg = pd.read_csv(C.TABLES_DIR / "segment_ad_bucket.csv")
    seg["ad_bucket"] = pd.Categorical(seg.ad_bucket.astype(str), C.BUCKET_LABELS, ordered=True)
    seg = seg.sort_values("ad_bucket")
    sig = seg[seg.significant_holm]
    peak = seg.sort_values("abs_diff", ascending=False).iloc[0]
    conc = json.loads((C.TABLES_DIR / "concentration.json").read_text())["top20pct_users_share_of_conversions"]
    _kpi(fig, 0.03, 0.77, 0.225, 0.13, "MEAN ADS: CONVERTERS", f"{m['ads_seen_converted_mean']:.0f}", f"vs {m['ads_seen_nonconverted_mean']:.0f} for non-converters", C.C_GOOD)
    _kpi(fig, 0.2675, 0.77, 0.225, 0.13, "MEDIAN ADS: CONVERTERS", f"{m['ads_seen_converted_median']:.0f}", f"vs {m['ads_seen_nonconverted_median']:.0f} for non-converters", C.C_AD)
    _kpi(fig, 0.5, 0.77, 0.225, 0.13, "BIGGEST UPLIFT BUCKET", f"{peak.ad_bucket} ads", f"+{peak.abs_diff*100:.1f} pp ({peak.cr_ad*100:.1f}% vs {peak.cr_psa*100:.1f}%)", C.C_GOOD)
    _kpi(fig, 0.7325, 0.77, 0.235, 0.13, "TOP 20% MOST-EXPOSED USERS", f"{conc*100:.0f}%", "of all conversions", C.C_PSA)

    ax = _card_axes(fig, [0.04, 0.41, 0.44, 0.30], "Conversion rate by ads seen")
    x = np.arange(len(seg))
    ax.bar(x - 0.2, seg.cr_ad * 100, 0.4, color=C.C_AD, label="Ad"); ax.bar(x + 0.2, seg.cr_psa * 100, 0.4, color=C.C_PSA, label="PSA")
    ax.set_xticks(x); ax.set_xticklabels(seg.ad_bucket); ax.legend(); ax.set_ylabel("%"); ax.set_xlabel("Total ads seen")

    ax = _card_axes(fig, [0.55, 0.41, 0.41, 0.30], "Uplift (pp) by ads seen - dark blue = significant (Holm)")
    cols = [C.C_GOOD if s else C.C_GREY for s in seg.significant_holm]
    ax.bar(seg.ad_bucket.astype(str), seg.abs_diff * 100, color=cols,
           yerr=[(seg.abs_diff - seg.diff_ci_low) * 100, (seg.diff_ci_high - seg.abs_diff) * 100], capsize=3)
    ax.axhline(0, color=C.C_DARK, lw=0.8); ax.set_xlabel("Total ads seen"); ax.set_ylabel("pp")

    ax = _card_axes(fig, [0.04, 0.05, 0.44, 0.27], "Distribution of ads seen (log scale)")
    bins = np.logspace(0, np.log10(df.total_ads.max()), 45)
    ax.hist(df[df.converted == 0].total_ads, bins=bins, color=C.C_GREY, alpha=0.7, density=True, label="Not converted")
    ax.hist(df[df.converted == 1].total_ads, bins=bins, color=C.C_GOOD, alpha=0.7, density=True, label="Converted")
    ax.set_xscale("log"); ax.legend(); ax.set_xlabel("Total ads seen")

    box = fig.add_axes([0.55, 0.05, 0.41, 0.27]); box.axis("off")
    box.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0,rounding_size=0.03", fc="white", ec="#E5E7EB", lw=1.5))
    box.text(0.04, 0.88, "READING THE CHART", fontsize=12, fontweight="bold", color=C.C_AD)
    lines = ["- At 20 or fewer ads, Ad and PSA convert at similar (low) rates.",
             f"- Significant uplift appears at {', '.join(sig.ad_bucket.astype(str))} ads.",
             "- Conversion is concentrated in the heaviest-exposure users.",
             "- More ads go hand-in-hand with more conversion, but heavy users are",
             "  also more engaged, so this is correlation, not proof that more",
             "  frequency causes more conversions. Test frequency caps to confirm."]
    for i, t in enumerate(lines):
        box.text(0.04, 0.72 - i * 0.11, t, fontsize=10.5, color=C.C_DARK, va="center")
    fig.savefig(C.IMG_DASH / "dashboard_3_ad_exposure.png", facecolor=fig.get_facecolor()); plt.close(fig)


def run():
    C.apply_style()
    df, m = load_clean(), _metrics()
    onepage(df, m); page1_executive(df, m); page2_timing(df, m); page3_exposure(df, m)
    print("Dashboards saved to", C.IMG_DASH)



# ---------------------------------------------------------------------------
# Single-page dashboard (README hero image): images/marketing_ab_dashboard.png
# ---------------------------------------------------------------------------
NAVY = "#0B2E6B"


def _panel(fig, rect, title):
    """White card with navy title bar; returns the plotting axes."""
    x, y, w, h = rect
    bg = fig.add_axes([x, y, w, h]); bg.axis("off")
    bg.add_patch(plt.Rectangle((0, 0), 1, 1, fc="white", ec="#BFD0EA", lw=1.2, transform=bg.transAxes))
    bg.add_patch(plt.Rectangle((0, 0.92), 1, 0.08, fc=NAVY, transform=bg.transAxes))
    bg.text(0.03, 0.96, title, color="white", fontsize=12.5, fontweight="bold", va="center", transform=bg.transAxes)
    ax = fig.add_axes([x + 0.045 * w, y + 0.13 * h, 0.92 * w, 0.70 * h])
    ax.set_facecolor("white")
    return ax


def onepage(df, m):
    day = pd.read_csv(C.TABLES_DIR / "segment_day.csv")
    hour = pd.read_csv(C.TABLES_DIR / "segment_hour.csv")
    bucket = pd.read_csv(C.TABLES_DIR / "segment_ad_bucket.csv")
    bucket["ad_bucket"] = pd.Categorical(bucket.ad_bucket.astype(str), C.BUCKET_LABELS, ordered=True)
    bucket = bucket.sort_values("ad_bucket")
    fig = plt.figure(figsize=(16, 15.2)); fig.patch.set_facecolor("#EAF1FB")

    # header
    hd = fig.add_axes([0.01, 0.905, 0.98, 0.088]); hd.axis("off")
    hd.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0,rounding_size=0.02", fc=NAVY, ec=NAVY, transform=hd.transAxes))
    hd.text(0.03, 0.70, "Marketing A/B Testing", color="white", fontsize=30, fontweight="bold", va="center", transform=hd.transAxes)
    hd.text(0.03, 0.40, "Conversion Analysis Dashboard", color="white", fontsize=16, fontweight="bold", va="center", transform=hd.transAxes)
    hd.text(0.03, 0.15, "Ad vs PSA: conversion, ad exposure and timing patterns (all figures computed from the 588,101-user dataset)", color="#D6E4FA", fontsize=10.5, va="center", transform=hd.transAxes)
    for x0, lab, val in ((0.63, "Total Records", f"{m['n_total']:,}"), (0.77, "Ad Group", f"{m['n_ad']:,}"), (0.90, "PSA Group", f"{m['n_psa']:,}")):
        hd.text(x0, 0.68, lab, color="white", fontsize=11, ha="center", transform=hd.transAxes)
        hd.text(x0, 0.35, val, color="white", fontsize=18, fontweight="bold", ha="center", transform=hd.transAxes)
        if x0 > 0.63: hd.plot([x0 - 0.065] * 2, [0.15, 0.85], color="#5A7DB8", lw=1, transform=hd.transAxes)

    # KPI cards
    k = [("Ad Group Conversion Rate", f"{m['cr_ad']*100:.3f}%", f"({m['conversions_ad']:,} / {m['n_ad']:,})", "#EAF3FF", C.C_AD),
         ("PSA Group Conversion Rate", f"{m['cr_psa']*100:.3f}%", f"({m['conversions_psa']:,} / {m['n_psa']:,})", "#E8F7F0", C.C_PSA),
         ("Absolute Difference", f"{m['abs_diff']*100:.3f} pp", f"({m['cr_ad']*100:.3f}% - {m['cr_psa']*100:.3f}%)", "#F1ECFB", "#6D3FC0"),
         ("Relative Lift (vs PSA)", f"{m['rel_lift']*100:.1f}%", "(Ad group higher)", "#FDF0E6", "#C2570C"),
         ("Statistical Significance", "p < 0.001", f"(z = {m['z']:.2f}, two-proportion z-test)", "#E8F7F0", "#0F7B5F")]
    for i, (t, v, s, bgc, c) in enumerate(k):
        ax = fig.add_axes([0.01 + i * 0.1975, 0.795, 0.19, 0.095]); ax.axis("off")
        ax.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0,rounding_size=0.05", fc=bgc, ec="#C9D6EA", lw=1.2, transform=ax.transAxes))
        ax.text(0.5, 0.78, t, ha="center", fontsize=11, fontweight="bold", color=c, transform=ax.transAxes)
        ax.text(0.5, 0.45, v, ha="center", fontsize=23, fontweight="bold", color=C.C_DARK, transform=ax.transAxes)
        ax.text(0.5, 0.14, s, ha="center", fontsize=9.5, color=C.C_GREY, transform=ax.transAxes)

    # row 1 panels
    ax = _panel(fig, [0.01, 0.51, 0.31, 0.27], "Conversion Rate Comparison (95% CI)")
    vals = [m["cr_ad"] * 100, m["cr_psa"] * 100]; cis = [m["cr_ad_ci"], m["cr_psa_ci"]]
    err = [[v - c[0] * 100 for v, c in zip(vals, cis)], [c[1] * 100 - v for v, c in zip(vals, cis)]]
    bars = ax.bar(["Ad", "PSA"], vals, color=[C.C_AD, C.C_PSA], width=0.5, yerr=err, capsize=6, ecolor=C.C_DARK)
    for b, v, c in zip(bars, vals, cis):
        ax.text(b.get_x() + b.get_width() / 2, c[1] * 100 + 0.08, f"{v:.3f}%", ha="center", fontweight="bold")
    ax.set_ylim(0, 3.3); ax.set_ylabel("Conversion rate (%)")

    ax = _panel(fig, [0.335, 0.51, 0.31, 0.27], "Conversion Rate by Total Ads Viewed")
    x = np.arange(len(bucket))
    ax.plot(x, bucket.cr_ad * 100, marker="o", color=C.C_AD, lw=2.2, label="Ad")
    ax.plot(x, bucket.cr_psa * 100, marker="o", color=C.C_PSA, lw=2.2, label="PSA")
    for xi, a, p in zip(x, bucket.cr_ad * 100, bucket.cr_psa * 100):
        if a > 2: ax.text(xi - 0.12, a + 0.9, f"{a:.1f}%", ha="right", fontsize=8.5, color=C.C_AD, fontweight="bold")
    ax.set_xticks(x); ax.set_xticklabels(bucket.ad_bucket.astype(str)); ax.set_xlabel("Total ads viewed")
    ax.set_ylabel("Conversion rate (%)"); ax.legend(loc="upper left")

    ax = _panel(fig, [0.66, 0.51, 0.33, 0.27], "Conversion Rate by Day")
    x = np.arange(7)
    b1 = ax.bar(x - 0.2, day.cr_ad * 100, 0.4, color=C.C_AD, label="Ad"); b2 = ax.bar(x + 0.2, day.cr_psa * 100, 0.4, color=C.C_PSA, label="PSA")
    for r, v in list(zip(b1, day.cr_ad * 100)) + list(zip(b2, day.cr_psa * 100)):
        ax.text(r.get_x() + r.get_width() / 2, v + 0.05, f"{v:.1f}", ha="center", fontsize=8)
    ax.set_xticks(x); ax.set_xticklabels([d[:3] for d in day.most_ads_day]); ax.set_ylabel("Conversion rate (%)"); ax.legend(ncol=2, loc="upper right")
    ax.set_ylim(0, 4.0)

    # row 2
    ax = _panel(fig, [0.01, 0.235, 0.31, 0.26], "Conversion Rate by Hour")
    ax.plot(hour.most_ads_hour, hour.cr_ad * 100, marker="o", ms=4, color=C.C_AD, lw=2, label="Ad")
    ax.plot(hour.most_ads_hour, hour.cr_psa * 100, marker="o", ms=4, color=C.C_PSA, lw=2, label="PSA")
    ax.set_xticks(range(0, 24, 2)); ax.set_xlabel("Hour of day (0-23)"); ax.set_ylabel("Conversion rate (%)"); ax.legend(loc="lower right")

    ad = df[df.test_group == "ad"].copy()
    ad["block"] = (ad.most_ads_hour // 3) * 3
    hm = ad.pivot_table(index="most_ads_day", columns="block", values="converted", aggfunc="mean", observed=True) * 100
    ax = _panel(fig, [0.335, 0.235, 0.31, 0.26], "Ad-Group Conversion % by Day and Time Block")
    im = ax.imshow(hm.values, aspect="auto", cmap="Blues"); ax.grid(False)
    ax.set_yticks(range(7)); ax.set_yticklabels([d[:3] for d in hm.index])
    ax.set_xticks(range(8)); ax.set_xticklabels([f"{h:02d}-{h+2:02d}" for h in hm.columns], fontsize=8)
    for i in range(hm.shape[0]):
        for j in range(hm.shape[1]):
            v = hm.values[i, j]; ax.text(j, i, f"{v:.1f}", ha="center", va="center", fontsize=8, color="white" if v > hm.values.max() * 0.6 else C.C_DARK)
    ax.set_xlabel("Hour block (peak ad hour)")

    # insights
    ins = fig.add_axes([0.66, 0.235, 0.33, 0.26]); ins.axis("off")
    ins.add_patch(plt.Rectangle((0, 0), 1, 1, fc="white", ec="#BFD0EA", lw=1.2, transform=ins.transAxes))
    ins.add_patch(plt.Rectangle((0, 0.92), 1, 0.08, fc=NAVY, transform=ins.transAxes))
    ins.text(0.03, 0.96, "Key Insights", color="white", fontsize=12.5, fontweight="bold", va="center", transform=ins.transAxes)
    bd = day.sort_values("abs_diff", ascending=False).iloc[0]
    th = hour[hour.n_psa >= 200].sort_values("cr_ad", ascending=False).iloc[0]
    nsig = ", ".join(d[:3] for d in m["days_not_significant"])
    items = [("Ad group performs better", f"{m['cr_ad']*100:.3f}% vs {m['cr_psa']*100:.3f}% conversion: {m['rel_lift']*100:.1f}% relative lift."),
             ("Statistically significant", f"p < 0.001; 95% CI for the gap {m['abs_diff_ci'][0]*100:.2f} to {m['abs_diff_ci'][1]*100:.2f} pp."),
             ("Strongest uplift day", f"{bd.most_ads_day}: Ad {bd.cr_ad*100:.1f}% vs PSA {bd.cr_psa*100:.1f}%. No reliable lift on {nsig}."),
             ("Peak hour", f"{int(th.most_ads_hour):02d}:00 for the Ad group ({th.cr_ad*100:.1f}%); hourly PSA rates are noisy."),
             ("Higher exposure = higher conversion", "Ad lift appears only at 21+ ads; at 20 or fewer, Ad and PSA convert alike.")]
    for i, (h, t) in enumerate(items):
        yy = 0.80 - i * 0.165
        ins.add_patch(plt.Circle((0.06, yy), 0.035, fc=C.C_AD, ec="none", transform=ins.transAxes))
        ins.text(0.06, yy, str(i + 1), color="white", ha="center", va="center", fontsize=10, fontweight="bold", transform=ins.transAxes)
        ins.text(0.12, yy + 0.035, h, fontsize=10.5, fontweight="bold", color=NAVY, va="center", transform=ins.transAxes)
        ins.text(0.12, yy - 0.04, t, fontsize=8.8, color=C.C_DARK, va="center", transform=ins.transAxes, wrap=True)

    # conclusion
    cc = fig.add_axes([0.01, 0.012, 0.98, 0.205]); cc.axis("off")
    cc.add_patch(plt.Rectangle((0, 0), 1, 1, fc="white", ec="#BFD0EA", lw=1.2, transform=cc.transAxes))
    cc.add_patch(plt.Rectangle((0, 0.78), 1, 0.22, fc=NAVY, transform=cc.transAxes))
    cc.text(0.015, 0.89, "Overall Conclusion", color="white", fontsize=13, fontweight="bold", va="center", transform=cc.transAxes)
    lines = [f"1. The ad group converts at a significantly higher rate than the PSA group (+{m['abs_diff']*100:.2f} pp, +{m['rel_lift']*100:.0f}% relative, p < 0.001):",
             f"    about {m['incremental_conversions']:,.0f} incremental conversions, roughly {m['incremental_share_of_ad_conversions']*100:.0f}% of ad-group conversions.",
             "2. The lift is concentrated among users who saw 21+ ads and is strongest early in the week. Ads viewed is recorded after assignment, so this shows where",
             "    the lift appears; it does not prove that more ads cause more conversions.",
             "3. Before scaling: confirm tracking, add spend and revenue to compute cost per incremental conversion, and run a follow-up test that randomises ad frequency."]
    for i, t in enumerate(lines):
        cc.text(0.015, 0.64 - i * 0.135, t, fontsize=10.3, color=C.C_DARK, va="center", transform=cc.transAxes)
    fig.savefig(C.IMG_ROOT / "marketing_ab_dashboard.png", facecolor=fig.get_facecolor()); plt.close(fig)


if __name__ == "__main__":
    run()
