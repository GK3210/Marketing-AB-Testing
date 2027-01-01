# Power BI Build Guide - Marketing A/B Testing Dashboard

This guide recreates `images/marketing_ab_dashboard.png` as an interactive Power BI report.
All numbers should match the table at the end of this file; if they do not, a step was missed.

## 1. Load the data
1. **Home > Get data > Text/CSV** and select `data/marketing_AB_cleaned.csv` (588,101 rows).
2. In **Power Query** set types: `user_id` Whole number, `test_group` Text, `converted` Whole number, `total_ads` Whole number, `most_ads_day` Text, `most_ads_hour` Whole number.
3. Add two columns (**Add column > Conditional column** or Custom column):

```
Ad Bucket =
  if [total_ads] = 1 then "1"
  else if [total_ads] <= 5 then "2-5"
  else if [total_ads] <= 10 then "6-10"
  else if [total_ads] <= 20 then "11-20"
  else if [total_ads] <= 50 then "21-50"
  else if [total_ads] <= 100 then "51-100"
  else ">100"
```
```
Day Of Week No =   // for sorting
  if [most_ads_day] = "Monday" then 1 else if [most_ads_day] = "Tuesday" then 2
  else if [most_ads_day] = "Wednesday" then 3 else if [most_ads_day] = "Thursday" then 4
  else if [most_ads_day] = "Friday" then 5 else if [most_ads_day] = "Saturday" then 6 else 7
```
4. **Close & Apply**. In the Data view, select `most_ads_day` > **Sort by column** > `Day Of Week No`. Create a small table `BucketOrder` (Ad Bucket, Sort 1-7) or add an `Ad Bucket No` column the same way and sort `Ad Bucket` by it.

## 2. DAX measures (create a `_Measures` table)
```DAX
Users            = DISTINCTCOUNT ( marketing_AB_cleaned[user_id] )
Conversions      = SUM ( marketing_AB_cleaned[converted] )
Conversion Rate  = DIVIDE ( [Conversions], [Users] )

Ad Users         = CALCULATE ( [Users],       marketing_AB_cleaned[test_group] = "ad" )
PSA Users        = CALCULATE ( [Users],       marketing_AB_cleaned[test_group] = "psa" )
Ad Conversions   = CALCULATE ( [Conversions], marketing_AB_cleaned[test_group] = "ad" )
PSA Conversions  = CALCULATE ( [Conversions], marketing_AB_cleaned[test_group] = "psa" )
Ad CR            = DIVIDE ( [Ad Conversions],  [Ad Users] )
PSA CR           = DIVIDE ( [PSA Conversions], [PSA Users] )

Uplift (pp)      = ( [Ad CR] - [PSA CR] ) * 100
Relative Lift    = DIVIDE ( [Ad CR] - [PSA CR], [PSA CR] )
Incremental Conv = ( [Ad CR] - [PSA CR] ) * [Ad Users]

Pooled CR        = DIVIDE ( [Ad Conversions] + [PSA Conversions], [Ad Users] + [PSA Users] )
Z Score          =
VAR se = SQRT ( [Pooled CR] * ( 1 - [Pooled CR] ) * ( DIVIDE ( 1, [Ad Users] ) + DIVIDE ( 1, [PSA Users] ) ) )
RETURN DIVIDE ( [Ad CR] - [PSA CR], se )
P Value          = 2 * ( 1 - NORM.S.DIST ( ABS ( [Z Score] ), TRUE ) )
Significant?     = IF ( [P Value] < 0.05, "Yes", "No" )
```
Note: `Z Score` / `P Value` are valid at any filter context that contains both groups (for example by day), but `test_group` must **not** be used as a slicer or axis on the same visual.

## 3. Report page layout (16:9, dark-blue theme `#0B2E6B`, Ad `#2878D0`, PSA `#2CA579`)

| Zone | Visual | Fields |
|---|---|---|
| Header | Text boxes + 3 **Card** visuals | `Users`, `Ad Users`, `PSA Users` |
| KPI row | 5 **Card** visuals | `Ad CR`, `PSA CR`, `Uplift (pp)`, `Relative Lift`, `P Value` |
| Row 1 left | **Clustered column** | Axis: `test_group`; Values: `Conversion Rate` |
| Row 1 middle | **Line chart** | Axis: `Ad Bucket`; Legend: `test_group`; Values: `Conversion Rate` |
| Row 1 right | **Clustered column** | Axis: `most_ads_day`; Legend: `test_group`; Values: `Conversion Rate` |
| Row 2 left | **Line chart** | Axis: `most_ads_hour`; Legend: `test_group`; Values: `Conversion Rate` |
| Row 2 middle | **Matrix** (conditional-format background) | Rows: `most_ads_day`; Columns: `most_ads_hour`; Values: `Ad CR` |
| Row 2 right | Text box | Key insights (copy from the README) |
| Slicers | **Slicer** | `most_ads_day`, `Ad Bucket` |

Format all rates as percentage with 2-3 decimals. Turn on data labels for the column charts.

## 4. Validate before publishing
| Check | Expected value |
|---|---|
| Users | 588,101 (Ad 564,577 / PSA 23,524) |
| Ad CR / PSA CR | 2.555% / 1.785% |
| Uplift (pp) / Relative lift | 0.769 / 43.1% |
| Z score / P value | 7.37 / 1.7E-13 |
| Incremental conversions | about 4,343 |
| Best uplift day | Tuesday (+1.60 pp); highest Ad rate: Monday 3.32% |
| Ad CR by bucket | >100 ads: 17.1%; 51-100: 11.6%; 21-50: 2.9% |

Tip: the day x hour matrix has sparse PSA cells; show it for the Ad group only (as in the PNG) or aggregate hours into 3-hour blocks.
