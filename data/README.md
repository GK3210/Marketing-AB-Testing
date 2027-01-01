# Data

| File | In Git? | Description |
|---|---|---|
| `marketing_AB.csv` | No (ignored, 22 MB) | Raw Kaggle "Marketing A/B Testing" dataset, 588,101 rows, 7 columns (includes an unnamed index column). **Download it and place it in this folder** before running the pipeline. |
| `marketing_AB_cleaned.csv` | Yes | Cleaned data written by `src/analyze_marketing_ab.py`: index column removed, snake_case column names, `converted` stored as 1/0. 588,101 rows, 6 columns. |
| `processed/marketing_ab_features.csv` | No (re-generated) | Cleaned data plus engineered features (exposure bucket, day-part, weekend flag, log of ads). Created by `src/data_prep.py`. |

## Column dictionary

| Column | Type | Description |
|---|---|---|
| `user_id` | integer | Unique user identifier |
| `test_group` | text | `ad` = saw advertisements (treatment); `psa` = saw public service announcements (control) |
| `converted` | 1 / 0 | Whether the user converted (outcome metric) |
| `total_ads` | integer | Number of ads (or PSAs) the user saw |
| `most_ads_day` | text | Day of the week on which the user saw the most ads |
| `most_ads_hour` | integer 0-23 | Hour of the day in which the user saw the most ads |

Engineered features (in `processed/marketing_ab_features.csv`): `is_weekend`, `daypart`, `ad_bucket`
(1, 2-5, 6-10, 11-20, 21-50, 51-100, >100), `log_total_ads`, `is_treatment`.

## Data quality (verified)

0 missing values, 0 duplicate rows, 0 duplicate user IDs, no invalid hours/days/ad counts.
`total_ads` is heavily right-skewed (median 13, 99th percentile 202, maximum 2,065); outliers are
genuine heavy users and are kept.
