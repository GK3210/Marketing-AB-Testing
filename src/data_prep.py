"""Load, validate, clean and enrich the raw A/B test data."""
import json
import numpy as np
import pandas as pd
from src import config as C


def load_raw(path=None) -> pd.DataFrame:
    path = path or C.RAW_FILE
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found. Place the Kaggle 'marketing_AB.csv' file in data/ (see data/README.md)."
        )
    return pd.read_csv(path)


def clean(raw: pd.DataFrame):
    """Return (clean_df, data_quality_dict)."""
    dq = {"raw_rows": int(len(raw)), "raw_columns": list(raw.columns)}
    df = raw.copy()
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    unnamed = [c for c in df.columns if c.startswith("unnamed")]
    df = df.drop(columns=unnamed)
    dq["dropped_index_columns"] = unnamed

    dq["missing_values"] = {k: int(v) for k, v in df.isna().sum().items()}
    dq["duplicate_rows"] = int(df.duplicated().sum())
    dq["duplicate_user_ids"] = int(df["user_id"].duplicated().sum())
    dq["invalid_hours"] = int((~df["most_ads_hour"].between(0, 23)).sum())
    dq["invalid_days"] = int((~df["most_ads_day"].isin(C.DAY_ORDER)).sum())
    dq["invalid_total_ads"] = int((df["total_ads"] < 1).sum())
    dq["unexpected_groups"] = int((~df["test_group"].isin(["ad", "psa"])).sum())

    q1, q3 = df["total_ads"].quantile([0.25, 0.75])
    iqr_cap = q3 + 1.5 * (q3 - q1)
    dq["total_ads_iqr_upper_fence"] = float(iqr_cap)
    dq["total_ads_outliers_above_fence"] = int((df["total_ads"] > iqr_cap).sum())
    dq["total_ads_outlier_share"] = float((df["total_ads"] > iqr_cap).mean())
    dq["total_ads_p99"] = float(df["total_ads"].quantile(0.99))
    dq["total_ads_max"] = int(df["total_ads"].max())
    dq["outlier_treatment"] = "Retained (genuine heavy users); handled with log scale and non-parametric tests."

    df["converted"] = df["converted"].astype(int)
    df["most_ads_day"] = pd.Categorical(df["most_ads_day"], categories=C.DAY_ORDER, ordered=True)
    df["is_weekend"] = df["most_ads_day"].isin(["Saturday", "Sunday"]).astype(int)
    df["daypart"] = pd.cut(df["most_ads_hour"], [-1, 5, 11, 17, 23], labels=C.DAYPART_ORDER)
    df["ad_bucket"] = pd.cut(df["total_ads"], C.BUCKET_EDGES, labels=C.BUCKET_LABELS)
    df["log_total_ads"] = np.log1p(df["total_ads"])
    df["is_treatment"] = (df["test_group"] == "ad").astype(int)

    dq["clean_rows"] = int(len(df))
    dq["clean_columns"] = list(df.columns)
    return df, dq


def run():
    raw = load_raw()
    df, dq = clean(raw)
    df.to_csv(C.CLEAN_FILE, index=False)
    (C.RESULTS_DIR / "data_quality.json").write_text(json.dumps(dq, indent=2))
    print(f"Cleaned data saved: {C.CLEAN_FILE}  ({len(df):,} rows)")
    return df, dq


def load_clean() -> pd.DataFrame:
    """Load the cleaned file, restoring categorical dtypes."""
    if not C.CLEAN_FILE.exists():
        return run()[0]
    df = pd.read_csv(C.CLEAN_FILE)
    df["most_ads_day"] = pd.Categorical(df["most_ads_day"], categories=C.DAY_ORDER, ordered=True)
    df["daypart"] = pd.Categorical(df["daypart"], categories=C.DAYPART_ORDER, ordered=True)
    df["ad_bucket"] = pd.Categorical(df["ad_bucket"].astype(str), categories=C.BUCKET_LABELS, ordered=True)
    return df


if __name__ == "__main__":
    run()
