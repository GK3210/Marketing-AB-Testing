"""Exploratory data analysis: generates figures and summary tables."""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from src import config as C
from src.data_prep import load_clean

COL = {"ad": C.C_AD, "psa": C.C_PSA}


def _save(fig, name):
    fig.savefig(C.IMG_EDA / name)
    plt.close(fig)


def run():
    C.apply_style()
    df = load_clean()

    # 01 group split + overall conversion
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.3))
    cnt = df.test_group.value_counts().reindex(["ad", "psa"])
    axes[0].pie(cnt, labels=[f"{C.GROUP_LABEL[g]}\n{v:,} ({v/len(df)*100:.1f}%)" for g, v in cnt.items()],
                colors=[C.C_AD, C.C_PSA], startangle=90, wedgeprops={"width": 0.45, "edgecolor": "white"})
    axes[0].set_title("Users by test group")
    conv = df.converted.value_counts().reindex([0, 1])
    axes[1].bar(["Not converted", "Converted"], conv, color=[C.C_GREY, C.C_GOOD], width=0.5)
    for i, v in enumerate(conv):
        axes[1].text(i, v, f"{v:,}\n({v/len(df)*100:.2f}%)", ha="center", va="bottom")
    axes[1].set_ylim(0, conv.max() * 1.18)
    axes[1].set_title("Overall conversion (class imbalance)")
    axes[1].yaxis.set_major_formatter(lambda x, _: f"{x/1e3:.0f}k")
    fig.tight_layout(); _save(fig, "01_group_split_and_conversion.png")

    # 02 distribution of total ads (log-x)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.3))
    bins = np.logspace(0, np.log10(df.total_ads.max()), 50)
    for g in ("ad", "psa"):
        axes[0].hist(df[df.test_group == g].total_ads, bins=bins, alpha=0.65, color=COL[g],
                     label=C.GROUP_LABEL[g], density=True)
    axes[0].set_xscale("log"); axes[0].set_xlabel("Total ads seen (log scale)"); axes[0].set_ylabel("Density")
    axes[0].set_title("Distribution of ads seen is heavily right-skewed"); axes[0].legend()
    qs = df.total_ads.quantile([.25, .5, .75, .9, .99])
    axes[1].bar([f"P{int(q*100)}" for q in qs.index], qs.values, color=C.C_AD)
    for i, v in enumerate(qs.values):
        axes[1].text(i, v + 3, f"{v:.0f}", ha="center")
    axes[1].set_title("Ads seen: percentiles"); axes[1].set_ylabel("Ads seen")
    fig.tight_layout(); _save(fig, "02_total_ads_distribution.png")

    # 03 ads seen: converted vs not
    fig, ax = plt.subplots(figsize=(7, 4.5))
    data = [df[df.converted == 0].total_ads, df[df.converted == 1].total_ads]
    bp = ax.boxplot(data, tick_labels=["Not converted", "Converted"], patch_artist=True, showfliers=False, widths=0.5)
    for patch, c in zip(bp["boxes"], [C.C_GREY, C.C_GOOD]):
        patch.set_facecolor(c); patch.set_alpha(0.75)
    for i, d in enumerate(data, 1):
        ax.text(i, d.median(), f"  median {d.median():.0f}\n  mean {d.mean():.0f}", va="center", ha="left", fontsize=9)
    ax.set_ylabel("Total ads seen"); ax.set_title("Converters saw far more ads (outliers hidden)")
    _save(fig, "03_ads_seen_converted_vs_not.png")

    # 04 conversion by ad-exposure bucket (both groups) + user share
    t = df.groupby(["ad_bucket", "test_group"], observed=True).converted.mean().unstack() * 100
    sz = df.groupby("ad_bucket", observed=True).size()
    fig, ax = plt.subplots(figsize=(9.5, 4.6))
    x = np.arange(len(t)); w = 0.38
    ax.bar(x - w / 2, t["ad"], w, color=C.C_AD, label="Ad"); ax.bar(x + w / 2, t["psa"], w, color=C.C_PSA, label="PSA")
    ax.set_xticks(x); ax.set_xticklabels([f"{b}\n(n={sz[b]/1e3:.0f}k)" for b in t.index])
    ax.set_xlabel("Total ads seen"); ax.set_ylabel("Conversion rate (%)")
    ax.set_title("Conversion climbs steeply with ad exposure"); ax.legend()
    _save(fig, "04_conversion_by_ad_exposure.png")

    # 05 day of week volume + conversion
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.4))
    vol = df.groupby("most_ads_day", observed=True).size()
    axes[0].bar(vol.index.str[:3], vol, color=C.C_AD)
    axes[0].set_title("Users by day of peak ad exposure"); axes[0].yaxis.set_major_formatter(lambda v, _: f"{v/1e3:.0f}k")
    cd = df.groupby(["most_ads_day", "test_group"], observed=True).converted.mean().unstack() * 100
    x = np.arange(7)
    axes[1].bar(x - 0.2, cd["ad"], 0.4, color=C.C_AD, label="Ad"); axes[1].bar(x + 0.2, cd["psa"], 0.4, color=C.C_PSA, label="PSA")
    axes[1].set_xticks(x); axes[1].set_xticklabels([d[:3] for d in C.DAY_ORDER])
    axes[1].set_ylabel("Conversion rate (%)"); axes[1].set_title("Conversion rate by day"); axes[1].legend()
    fig.tight_layout(); _save(fig, "05_day_of_week.png")

    # 06 hour of day
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.4))
    hv = df.groupby("most_ads_hour").size()
    axes[0].bar(hv.index, hv, color=C.C_AD); axes[0].set_xticks(range(0, 24, 2))
    axes[0].set_xlabel("Hour of day"); axes[0].set_title("Users by hour of peak ad exposure")
    axes[0].yaxis.set_major_formatter(lambda v, _: f"{v/1e3:.0f}k")
    ch = df.groupby(["most_ads_hour", "test_group"]).converted.mean().unstack() * 100
    axes[1].plot(ch.index, ch["ad"], marker="o", color=C.C_AD, label="Ad")
    axes[1].plot(ch.index, ch["psa"], marker="o", color=C.C_PSA, label="PSA")
    axes[1].set_xticks(range(0, 24, 2)); axes[1].set_xlabel("Hour of day"); axes[1].set_ylabel("Conversion rate (%)")
    axes[1].set_title("Conversion rate by hour"); axes[1].legend()
    fig.tight_layout(); _save(fig, "06_hour_of_day.png")

    # 07 heatmap day x hour (ad group conversion) + volume
    fig, axes = plt.subplots(1, 2, figsize=(15, 4.6))
    ad = df[df.test_group == "ad"]
    hm = ad.pivot_table(index="most_ads_day", columns="most_ads_hour", values="converted", aggfunc="mean",
                        observed=True) * 100
    im = axes[0].imshow(hm.values, aspect="auto", cmap="YlGnBu")
    axes[0].set_yticks(range(7)); axes[0].set_yticklabels([d[:3] for d in hm.index])
    axes[0].set_xticks(range(0, 24, 2)); axes[0].set_xticklabels(range(0, 24, 2))
    axes[0].set_title("Ad-group conversion rate (%) by day x hour"); axes[0].grid(False)
    fig.colorbar(im, ax=axes[0], fraction=0.025)
    hv2 = df.pivot_table(index="most_ads_day", columns="most_ads_hour", values="converted", aggfunc="size", observed=True)
    im2 = axes[1].imshow(hv2.values / 1e3, aspect="auto", cmap="Blues")
    axes[1].set_yticks(range(7)); axes[1].set_yticklabels([d[:3] for d in hv2.index])
    axes[1].set_xticks(range(0, 24, 2)); axes[1].set_xticklabels(range(0, 24, 2))
    axes[1].set_title("User volume (thousands) by day x hour"); axes[1].grid(False)
    fig.colorbar(im2, ax=axes[1], fraction=0.025)
    fig.tight_layout(); _save(fig, "07_heatmap_day_hour.png")

    # 08 cumulative share of conversions vs ads seen (concentration)
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    s = df.sort_values("total_ads")
    cu_users = np.arange(1, len(s) + 1) / len(s)
    cu_conv = s.converted.cumsum() / s.converted.sum()
    ax.plot(cu_users * 100, cu_conv * 100, color=C.C_AD, lw=2, label="Conversions")
    ax.plot([0, 100], [0, 100], color=C.C_GREY, ls="--", label="Even spread")
    ax.set_xlabel("Cumulative % of users (sorted by ads seen, low to high)"); ax.set_ylabel("Cumulative % of conversions")
    top20 = 1 - float(np.interp(0.8, cu_users, cu_conv))
    ax.set_title(f"Top 20% most-exposed users drive {top20*100:.0f}% of conversions"); ax.legend()
    _save(fig, "08_conversion_concentration.png")
    pd.Series({"top20pct_users_share_of_conversions": top20}).to_json(C.TABLES_DIR / "concentration.json")

    # 09 daypart x group
    dp = df.groupby(["daypart", "test_group"], observed=True).converted.mean().unstack() * 100
    fig, ax = plt.subplots(figsize=(8, 4.4))
    x = np.arange(len(dp))
    ax.bar(x - 0.2, dp["ad"], 0.4, color=C.C_AD, label="Ad"); ax.bar(x + 0.2, dp["psa"], 0.4, color=C.C_PSA, label="PSA")
    ax.set_xticks(x); ax.set_xticklabels(dp.index); ax.set_ylabel("Conversion rate (%)")
    ax.set_title("Conversion rate by part of day"); ax.legend()
    _save(fig, "09_daypart.png")

    # summary tables
    df.groupby("test_group").agg(users=("user_id", "count"), conversions=("converted", "sum"),
                                 conversion_rate=("converted", "mean"), mean_ads=("total_ads", "mean"),
                                 median_ads=("total_ads", "median"), max_ads=("total_ads", "max")
                                 ).reset_index().to_csv(C.TABLES_DIR / "group_summary.csv", index=False)
    df.groupby("ad_bucket", observed=True).agg(users=("user_id", "count"), conversion_rate=("converted", "mean")
                                              ).reset_index().to_csv(C.TABLES_DIR / "ad_bucket_overall.csv", index=False)
    df.total_ads.describe(percentiles=[.25, .5, .75, .9, .95, .99]).to_csv(C.TABLES_DIR / "total_ads_describe.csv")
    print("EDA figures saved to", C.IMG_EDA)


if __name__ == "__main__":
    run()
