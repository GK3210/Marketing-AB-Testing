
"""
Marketing A/B Testing Project
Purpose:
- Clean and validate marketing campaign data
- Compare Ad and PSA conversion rates
- Test statistical significance
- Analyze exposure, day, and hour patterns
- Export analysis results and dashboard-ready charts

Expected input:
    data/marketing_AB.csv   (raw Kaggle file; not committed to Git)

Run (from the project root):
    python src/analyze_marketing_ab.py

Outputs:
    data/marketing_AB_cleaned.csv
    outputs/*.csv, outputs/analysis_summary.txt
    images/*.png
"""

from pathlib import Path
import warnings

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.stats import norm

warnings.filterwarnings("ignore", category=FutureWarning)

# --------------------------------------------------
# 1. PROJECT PATHS AND CONFIGURATION
# --------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent.parent

POSSIBLE_INPUTS = [
    PROJECT_DIR / "data" / "marketing_AB.csv",
    PROJECT_DIR / "marketing_AB.csv",
    PROJECT_DIR / "data" / "marketing_AB_cleaned.csv",
]

INPUT_FILE = next(
    (path for path in POSSIBLE_INPUTS if path.exists()),
    None
)

OUTPUT_DIR = PROJECT_DIR / "outputs"
REPORT_DIR = OUTPUT_DIR            # CSV tables and summary live directly in outputs/
CHART_DIR = PROJECT_DIR / "images"  # PNG charts live in images/
CLEANED_FILE = PROJECT_DIR / "data" / "marketing_AB_cleaned.csv"

for folder in [OUTPUT_DIR, CHART_DIR, CLEANED_FILE.parent]:
    folder.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# 2. LOAD DATA
# --------------------------------------------------

def load_data():
    """Load the first available supported input dataset."""

    if INPUT_FILE is None:
        expected = "\n".join(str(p) for p in POSSIBLE_INPUTS)
        raise FileNotFoundError(
            "Dataset not found. Place marketing_AB.csv in one of "
            f"these locations:\n{expected}"
        )

    df = pd.read_csv(INPUT_FILE)

    print("\n" + "=" * 60)
    print("MARKETING A/B TESTING ANALYSIS")
    print("=" * 60)
    print(f"Input file: {INPUT_FILE}")
    print(f"Original dataset shape: {df.shape}")

    return df


# --------------------------------------------------
# 3. CLEAN AND VALIDATE DATA
# --------------------------------------------------

def clean_data(df):
    """Standardize column names and validate the dataset."""

    df = df.copy()

    # Remove accidental index columns, if present.
    unnamed_columns = [
        col for col in df.columns
        if str(col).lower().startswith("unnamed:")
    ]
    df.drop(columns=unnamed_columns, inplace=True, errors="ignore")

    # Standardize column names.
    df.columns = (
        df.columns.astype(str)
        .str.strip()
        .str.lower()
        .str.replace(r"[^a-z0-9]+", "_", regex=True)
        .str.strip("_")
    )

    required_columns = {
        "user_id",
        "test_group",
        "converted",
        "total_ads",
        "most_ads_day",
        "most_ads_hour",
    }

    missing_columns = required_columns - set(df.columns)

    if missing_columns:
        raise ValueError(
            f"Required columns are missing: {sorted(missing_columns)}\n"
            f"Available columns: {list(df.columns)}"
        )

    # Standardize text fields.
    df["test_group"] = df["test_group"].astype("string").str.strip().str.lower()
    df["most_ads_day"] = df["most_ads_day"].astype("string").str.strip()
    df["most_ads_day"] = df["most_ads_day"].str.title()

    # Convert numeric fields safely.
    for col in ["converted", "total_ads", "most_ads_hour"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Check data quality before dropping invalid records.
    missing_before = df.isna().sum()
    duplicate_rows_before = int(df.duplicated().sum())
    duplicate_users_before = int(df["user_id"].duplicated().sum())

    valid_groups = {"ad", "psa"}

    valid_mask = (
        df["user_id"].notna()
        & df["test_group"].isin(valid_groups)
        & df["converted"].isin([0, 1])
        & df["total_ads"].notna()
        & (df["total_ads"] >= 0)
        & df["most_ads_hour"].between(0, 23)
        & df["most_ads_day"].notna()
    )

    invalid_rows = int((~valid_mask).sum())
    df = df.loc[valid_mask].copy()

    # Integer types are appropriate for these columns.
    df["converted"] = df["converted"].astype(int)
    df["total_ads"] = df["total_ads"].astype(int)
    df["most_ads_hour"] = df["most_ads_hour"].astype(int)

    # Keep one row per user, retaining the first occurrence.
    duplicate_users_after_validation = int(df["user_id"].duplicated().sum())
    if duplicate_users_after_validation:
        df = df.drop_duplicates(subset="user_id", keep="first").copy()

    print("\nDATA QUALITY SUMMARY")
    print("-" * 60)
    print(f"Rows removed for invalid/missing required data: {invalid_rows}")
    print(f"Duplicate rows before validation: {duplicate_rows_before}")
    print(f"Duplicate user IDs before validation: {duplicate_users_before}")
    print(f"Duplicate users removed after validation: "
          f"{duplicate_users_after_validation}")
    print(f"Final cleaned dataset shape: {df.shape}")

    quality = pd.DataFrame({
        "check": [
            "Original row count",
            "Original column count",
            "Duplicate rows before cleaning",
            "Duplicate user IDs before cleaning",
            "Rows removed for invalid/missing required data",
            "Duplicate users removed",
            "Final row count",
        ],
        "value": [
            len(df) + invalid_rows + duplicate_users_after_validation,
            len(df.columns),
            duplicate_rows_before,
            duplicate_users_before,
            invalid_rows,
            duplicate_users_after_validation,
            len(df),
        ],
    })

    quality.to_csv(REPORT_DIR / "data_quality_summary.csv", index=False)

    # Save original missing-value counts for audit purposes.
    missing_before.rename("missing_values").to_csv(
        REPORT_DIR / "missing_values_before_cleaning.csv"
    )

    df.to_csv(CLEANED_FILE, index=False)

    return df


# --------------------------------------------------
# 4. EXPLORATORY DATA ANALYSIS
# --------------------------------------------------

def perform_eda(df):
    """Export descriptive statistics and group metrics."""

    print("\nEXPLORATORY DATA ANALYSIS")
    print("-" * 60)
    print("\nDataset information:")
    print(df.info())

    print("\nNumerical summary:")
    print(df.describe(include="all").to_string())

    df.describe(include="all").transpose().to_csv(
        REPORT_DIR / "descriptive_statistics.csv"
    )

    group_metrics = (
        df.groupby("test_group", observed=True)
        .agg(
            users=("user_id", "nunique"),
            conversions=("converted", "sum"),
            average_ads=("total_ads", "mean"),
            median_ads=("total_ads", "median"),
        )
        .reset_index()
    )

    group_metrics["non_conversions"] = (
        group_metrics["users"] - group_metrics["conversions"]
    )
    group_metrics["conversion_rate"] = (
        group_metrics["conversions"] / group_metrics["users"]
    )
    group_metrics["conversion_rate_pct"] = (
        group_metrics["conversion_rate"] * 100
    )

    group_metrics.to_csv(
        REPORT_DIR / "group_performance.csv", index=False
    )

    print("\nGROUP PERFORMANCE")
    print(group_metrics.to_string(index=False))

    return group_metrics


# --------------------------------------------------
# 5. A/B TEST AND STATISTICAL SIGNIFICANCE
# --------------------------------------------------

def run_ab_test(df):
    """
    Compare conversion proportions with a two-sided
    two-proportion z-test and calculate a 95% CI
    for the difference in conversion rates.
    """

    ad = df[df["test_group"] == "ad"]
    psa = df[df["test_group"] == "psa"]

    n_ad = len(ad)
    n_psa = len(psa)

    x_ad = int(ad["converted"].sum())
    x_psa = int(psa["converted"].sum())

    if min(n_ad, n_psa) == 0:
        raise ValueError("Both Ad and PSA groups must contain users.")

    p_ad = x_ad / n_ad
    p_psa = x_psa / n_psa
    difference = p_ad - p_psa

    # Pooled proportion for the null hypothesis p_ad = p_psa.
    pooled_rate = (x_ad + x_psa) / (n_ad + n_psa)

    standard_error_null = np.sqrt(
        pooled_rate * (1 - pooled_rate)
        * (1 / n_ad + 1 / n_psa)
    )

    z_statistic = difference / standard_error_null
    p_value = 2 * norm.sf(abs(z_statistic))

    # Unpooled standard error for the confidence interval.
    standard_error_ci = np.sqrt(
        p_ad * (1 - p_ad) / n_ad
        + p_psa * (1 - p_psa) / n_psa
    )

    ci_low = difference - 1.96 * standard_error_ci
    ci_high = difference + 1.96 * standard_error_ci

    relative_lift = (
        (difference / p_psa) * 100 if p_psa > 0 else np.nan
    )

    statistically_significant = p_value < 0.05

    result = pd.DataFrame([{
        "ad_users": n_ad,
        "ad_conversions": x_ad,
        "ad_conversion_rate": p_ad,
        "psa_users": n_psa,
        "psa_conversions": x_psa,
        "psa_conversion_rate": p_psa,
        "absolute_difference": difference,
        "absolute_difference_percentage_points": difference * 100,
        "relative_lift_pct": relative_lift,
        "z_statistic": z_statistic,
        "p_value": p_value,
        "confidence_interval_95_low": ci_low,
        "confidence_interval_95_high": ci_high,
        "statistically_significant_at_5pct": statistically_significant,
    }])

    result.to_csv(REPORT_DIR / "ab_test_results.csv", index=False)

    print("\nA/B TEST RESULTS")
    print("-" * 60)
    print(f"Ad conversion rate:  {p_ad:.4%}")
    print(f"PSA conversion rate: {p_psa:.4%}")
    print(f"Absolute difference: {difference * 100:.4f} percentage points")
    print(f"Relative lift vs PSA: {relative_lift:.2f}%")
    print(f"Z-statistic: {z_statistic:.4f}")
    print(f"P-value: {p_value:.6g}")
    print(
        "95% CI for difference: "
        f"{ci_low * 100:.4f} to {ci_high * 100:.4f} percentage points"
    )
    print(f"Significant at 5%: {statistically_significant}")

    return result


# --------------------------------------------------
# 6. ANALYZE AD EXPOSURE
# --------------------------------------------------

def analyze_exposure(df):
    """Compare conversion rates across ad-exposure buckets."""

    df = df.copy()

    bins = [-np.inf, 1, 5, 10, 20, 50, 100, np.inf]
    labels = ["1", "2-5", "6-10", "11-20", "21-50", "51-100", ">100"]

    df["exposure_bucket"] = pd.cut(
        df["total_ads"],
        bins=bins,
        labels=labels,
        right=True,
    )

    exposure = (
        df.groupby("exposure_bucket", observed=False)
        .agg(
            users=("user_id", "nunique"),
            conversions=("converted", "sum"),
        )
        .reset_index()
    )

    exposure["conversion_rate"] = (
        exposure["conversions"] / exposure["users"].replace(0, np.nan)
    )
    exposure["conversion_rate_pct"] = exposure["conversion_rate"] * 100

    exposure.to_csv(
        REPORT_DIR / "conversion_by_exposure.csv", index=False
    )

    print("\nCONVERSION BY AD EXPOSURE")
    print(exposure.to_string(index=False))

    return exposure


# --------------------------------------------------
# 6b. AD EXPOSURE BY TEST GROUP
# --------------------------------------------------

def analyze_exposure_by_group(df):
    """Conversion by exposure bucket for Ad and PSA separately.

    The pooled exposure table hides the most useful pattern: Ad and PSA
    convert alike for light users, and the Ad advantage appears only at
    higher exposure levels.
    """

    df = df.copy()
    bins = [-np.inf, 1, 5, 10, 20, 50, 100, np.inf]
    labels = ["1", "2-5", "6-10", "11-20", "21-50", "51-100", ">100"]
    df["exposure_bucket"] = pd.cut(df["total_ads"], bins=bins, labels=labels, right=True)

    table = (
        df.groupby(["exposure_bucket", "test_group"], observed=True)
        .agg(users=("user_id", "nunique"), conversions=("converted", "sum"))
        .reset_index()
    )
    table["conversion_rate_pct"] = table["conversions"] / table["users"] * 100
    table.to_csv(REPORT_DIR / "conversion_by_exposure_and_group.csv", index=False)

    pivot = table.pivot(index="exposure_bucket", columns="test_group",
                        values="conversion_rate_pct").reindex(labels)

    fig, ax = plt.subplots(figsize=(10, 5))
    pivot.plot(kind="bar", ax=ax, color={"ad": "#2878D0", "psa": "#2CA579"})
    ax.set_title("Conversion Rate by Total Ads Viewed and Test Group",
                 fontsize=14, weight="bold")
    ax.set_xlabel("Total ads viewed")
    ax.set_ylabel("Conversion rate (%)")
    ax.legend(title="Test group")
    ax.grid(axis="y", alpha=0.25)
    ax.set_axisbelow(True)
    plt.xticks(rotation=0)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "conversion_by_exposure_and_group.png", dpi=180)
    plt.close(fig)

    print("\nCONVERSION BY EXPOSURE AND GROUP")
    print(table.to_string(index=False))
    return table


# --------------------------------------------------
# 7. DAY AND HOUR ANALYSIS
# --------------------------------------------------

def analyze_time_patterns(df):
    """Export conversion metrics by day and hour."""

    day_order = [
        "Monday", "Tuesday", "Wednesday", "Thursday",
        "Friday", "Saturday", "Sunday"
    ]

    day_metrics = (
        df.groupby(["most_ads_day", "test_group"], observed=True)
        .agg(
            users=("user_id", "nunique"),
            conversions=("converted", "sum"),
        )
        .reset_index()
    )

    day_metrics["conversion_rate"] = (
        day_metrics["conversions"] / day_metrics["users"]
    )
    day_metrics["conversion_rate_pct"] = (
        day_metrics["conversion_rate"] * 100
    )
    day_metrics["most_ads_day"] = pd.Categorical(
        day_metrics["most_ads_day"],
        categories=day_order,
        ordered=True,
    )
    day_metrics = day_metrics.sort_values(
        ["most_ads_day", "test_group"]
    )

    day_metrics.to_csv(
        REPORT_DIR / "conversion_by_day.csv", index=False
    )

    hour_metrics = (
        df.groupby(["most_ads_hour", "test_group"], observed=True)
        .agg(
            users=("user_id", "nunique"),
            conversions=("converted", "sum"),
        )
        .reset_index()
    )

    hour_metrics["conversion_rate"] = (
        hour_metrics["conversions"] / hour_metrics["users"]
    )
    hour_metrics["conversion_rate_pct"] = (
        hour_metrics["conversion_rate"] * 100
    )

    hour_metrics.to_csv(
        REPORT_DIR / "conversion_by_hour.csv", index=False
    )

    day_hour = (
        df.groupby(
            ["most_ads_day", "most_ads_hour", "test_group"],
            observed=True
        )
        .agg(
            users=("user_id", "nunique"),
            conversions=("converted", "sum"),
        )
        .reset_index()
    )

    day_hour["conversion_rate"] = (
        day_hour["conversions"] / day_hour["users"]
    )
    day_hour["conversion_rate_pct"] = (
        day_hour["conversion_rate"] * 100
    )

    day_hour.to_csv(
        REPORT_DIR / "conversion_by_day_and_hour.csv", index=False
    )

    return day_metrics, hour_metrics, day_hour


# --------------------------------------------------
# 8. CREATE CHARTS
# --------------------------------------------------

def create_charts(df, group_metrics, exposure, day_metrics, hour_metrics):
    """Create PNG charts for the GitHub project and dashboard."""

    # Chart 1: Ad vs PSA conversion rate.
    fig, ax = plt.subplots(figsize=(8, 5))

    chart_data = group_metrics.set_index("test_group")
    names = ["ad", "psa"]
    values = [
        chart_data.loc[g, "conversion_rate_pct"]
        if g in chart_data.index else 0
        for g in names
    ]

    bars = ax.bar(
        ["Ad Group", "PSA Group"],
        values,
        color=["#2878D0", "#2CA579"],
        width=0.55,
    )

    ax.set_title("Conversion Rate: Ad vs PSA", fontsize=15, weight="bold")
    ax.set_ylabel("Conversion rate (%)")
    ax.grid(axis="y", alpha=0.25)
    ax.set_axisbelow(True)

    for bar, value in zip(bars, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height(),
            f"{value:.3f}%",
            ha="center",
            va="bottom",
            fontweight="bold",
        )

    fig.tight_layout()
    fig.savefig(CHART_DIR / "conversion_rate_comparison.png", dpi=180)
    plt.close(fig)

    # Chart 2: Conversion by exposure bucket.
    fig, ax = plt.subplots(figsize=(9, 5))

    exp = exposure.dropna(subset=["conversion_rate_pct"])
    ax.bar(
        exp["exposure_bucket"].astype(str),
        exp["conversion_rate_pct"],
        color="#2878D0",
    )
    ax.set_title("Conversion Rate by Total Ads Viewed", fontsize=14, weight="bold")
    ax.set_xlabel("Total ads viewed")
    ax.set_ylabel("Conversion rate (%)")
    ax.grid(axis="y", alpha=0.25)
    ax.set_axisbelow(True)

    fig.tight_layout()
    fig.savefig(CHART_DIR / "conversion_by_exposure.png", dpi=180)
    plt.close(fig)

    # Chart 3: Conversion by day and group.
    fig, ax = plt.subplots(figsize=(10, 5))

    day_pivot = day_metrics.pivot(
        index="most_ads_day",
        columns="test_group",
        values="conversion_rate_pct",
    )

    day_pivot = day_pivot.reindex(
        ["Monday", "Tuesday", "Wednesday", "Thursday",
         "Friday", "Saturday", "Sunday"]
    )

    day_pivot.plot(
        kind="bar",
        ax=ax,
        color={"ad": "#2878D0", "psa": "#2CA579"},
    )

    ax.set_title("Conversion Rate by Day", fontsize=14, weight="bold")
    ax.set_xlabel("Day")
    ax.set_ylabel("Conversion rate (%)")
    ax.legend(title="Test group")
    ax.grid(axis="y", alpha=0.25)
    ax.set_axisbelow(True)
    plt.xticks(rotation=30, ha="right")

    fig.tight_layout()
    fig.savefig(CHART_DIR / "conversion_by_day.png", dpi=180)
    plt.close(fig)

    # Chart 4: Conversion by hour and group.
    fig, ax = plt.subplots(figsize=(10, 5))

    hour_pivot = hour_metrics.pivot(
        index="most_ads_hour",
        columns="test_group",
        values="conversion_rate_pct",
    )

    hour_pivot.plot(
        kind="line",
        marker="o",
        ax=ax,
        color={"ad": "#2878D0", "psa": "#2CA579"},
    )

    ax.set_title("Conversion Rate by Hour of Day", fontsize=14, weight="bold")
    ax.set_xlabel("Hour of day (0-23)")
    ax.set_ylabel("Conversion rate (%)")
    ax.set_xticks(range(0, 24, 2))
    ax.legend(title="Test group")
    ax.grid(alpha=0.25)

    fig.tight_layout()
    fig.savefig(CHART_DIR / "conversion_by_hour.png", dpi=180)
    plt.close(fig)

    print(f"\nCharts saved to: {CHART_DIR}")


# --------------------------------------------------
# 9. GENERATE A TEXT SUMMARY
# --------------------------------------------------

def write_summary(ab_results, exposure, day_metrics, hour_metrics):
    """Write a concise, automatically generated project summary."""

    r = ab_results.iloc[0]

    best_exposure = exposure.dropna(
        subset=["conversion_rate_pct"]
    ).sort_values("conversion_rate_pct", ascending=False)

    best_day = (
        day_metrics[day_metrics["test_group"] == "ad"]
        .sort_values("conversion_rate_pct", ascending=False)
    )

    best_hour = (
        hour_metrics[hour_metrics["test_group"] == "ad"]
        .sort_values("conversion_rate_pct", ascending=False)
    )

    lines = [
        "MARKETING A/B TESTING — ANALYSIS SUMMARY",
        "=" * 50,
        "",
        f"Ad group conversion rate: {r['ad_conversion_rate']:.3%}",
        f"PSA group conversion rate: {r['psa_conversion_rate']:.3%}",
        (
            "Absolute difference: "
            f"{r['absolute_difference_percentage_points']:.4f} percentage points"
        ),
        f"Relative lift vs PSA: {r['relative_lift_pct']:.2f}%",
        f"Two-proportion z-test p-value: {r['p_value']:.6g}",
        (
            "Statistically significant at 5%: "
            f"{bool(r['statistically_significant_at_5pct'])}"
        ),
        (
            "95% confidence interval for difference: "
            f"{r['confidence_interval_95_low'] * 100:.4f} to "
            f"{r['confidence_interval_95_high'] * 100:.4f} percentage points"
        ),
        "",
        "Highest observed exposure-bucket conversion rate:",
    ]

    if not best_exposure.empty:
        row = best_exposure.iloc[0]
        lines.append(
            f"{row['exposure_bucket']}: {row['conversion_rate_pct']:.3f}%"
        )

    lines.append("")
    lines.append("Highest observed Ad-group day conversion rate:")

    if not best_day.empty:
        row = best_day.iloc[0]
        lines.append(
            f"{row['most_ads_day']}: {row['conversion_rate_pct']:.3f}%"
        )

    lines.append("")
    lines.append("Highest observed Ad-group hour conversion rate:")

    if not best_hour.empty:
        row = best_hour.iloc[0]
        lines.append(
            f"Hour {row['most_ads_hour']}: {row['conversion_rate_pct']:.3f}%"
        )

    lines.extend([
        "",
        "INTERPRETATION AND LIMITATIONS",
        "-" * 50,
        (
            "The observed conversion-rate difference is an association "
            "unless the experiment's random assignment and implementation "
            "are verified."
        ),
        (
            "Higher ad exposure may be associated with higher conversion, "
            "but this analysis alone does not prove that additional ads "
            "caused users to convert."
        ),
        (
            "Before making a campaign decision, validate assignment, "
            "sample-ratio balance, tracking, costs, revenue, and the "
            "experiment's stopping rules."
        ),
    ])

    summary_path = REPORT_DIR / "analysis_summary.txt"
    summary_path.write_text("\n".join(lines), encoding="utf-8")

    print(f"\nSummary saved to: {summary_path}")


# --------------------------------------------------
# 10. RUN THE COMPLETE ANALYSIS
# --------------------------------------------------

def main():
    raw_df = load_data()
    cleaned_df = clean_data(raw_df)

    group_metrics = perform_eda(cleaned_df)
    ab_results = run_ab_test(cleaned_df)
    exposure = analyze_exposure(cleaned_df)
    analyze_exposure_by_group(cleaned_df)

    day_metrics, hour_metrics, day_hour = analyze_time_patterns(
        cleaned_df
    )

    create_charts(
        cleaned_df,
        group_metrics,
        exposure,
        day_metrics,
        hour_metrics,
    )

    write_summary(
        ab_results,
        exposure,
        day_metrics,
        hour_metrics,
    )

    print("\n" + "=" * 60)
    print("ANALYSIS COMPLETED SUCCESSFULLY")
    print(f"Cleaned dataset: {CLEANED_FILE}")
    print(f"Tables folder:   {REPORT_DIR}")
    print(f"Charts folder:   {CHART_DIR}")
    print("=" * 60)


if __name__ == "__main__":
    main()
