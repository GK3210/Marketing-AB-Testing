-- =====================================================================
-- Marketing A/B Test - SQL analysis queries (ANSI SQL; tested on SQLite)
-- Table: marketing_ab(user_id, test_group, converted, total_ads,
--                     most_ads_day, most_ads_hour)
--   test_group : 'ad' (treatment) | 'psa' (control)
--   converted  : 1 / 0
-- =====================================================================

-- 1. Data quality: rows, distinct users, nulls ------------------------
SELECT COUNT(*)                          AS total_rows,
       COUNT(DISTINCT user_id)           AS distinct_users,
       SUM(CASE WHEN test_group   IS NULL THEN 1 ELSE 0 END) AS null_group,
       SUM(CASE WHEN converted    IS NULL THEN 1 ELSE 0 END) AS null_converted,
       SUM(CASE WHEN total_ads    IS NULL THEN 1 ELSE 0 END) AS null_total_ads
FROM marketing_ab;

-- 2. Headline A/B result: conversion rate, uplift, relative lift ------
WITH g AS (
    SELECT test_group,
           COUNT(*)       AS users,
           SUM(converted) AS conversions,
           1.0 * SUM(converted) / COUNT(*) AS conv_rate
    FROM marketing_ab
    GROUP BY test_group
)
SELECT a.users               AS ad_users,
       p.users               AS psa_users,
       a.conversions         AS ad_conversions,
       p.conversions         AS psa_conversions,
       ROUND(a.conv_rate * 100, 3)                    AS ad_cr_pct,
       ROUND(p.conv_rate * 100, 3)                    AS psa_cr_pct,
       ROUND((a.conv_rate - p.conv_rate) * 100, 3)    AS uplift_pp,
       ROUND((a.conv_rate / p.conv_rate - 1) * 100, 1) AS relative_lift_pct,
       ROUND((a.conv_rate - p.conv_rate) * a.users, 0) AS incremental_conversions
FROM g a JOIN g p ON a.test_group = 'ad' AND p.test_group = 'psa';

-- 3. Two-proportion z-statistic (|z| > 1.96 => significant at 5%) -----
WITH g AS (
    SELECT SUM(CASE WHEN test_group='ad'  THEN 1 ELSE 0 END)         AS n1,
           SUM(CASE WHEN test_group='psa' THEN 1 ELSE 0 END)         AS n2,
           SUM(CASE WHEN test_group='ad'  THEN converted ELSE 0 END) AS x1,
           SUM(CASE WHEN test_group='psa' THEN converted ELSE 0 END) AS x2
    FROM marketing_ab
), s AS (
    SELECT n1, n2, 1.0*x1/n1 AS p1, 1.0*x2/n2 AS p2, 1.0*(x1+x2)/(n1+n2) AS pp FROM g
)
SELECT ROUND((p1 - p2) / SQRT(pp * (1 - pp) * (1.0/n1 + 1.0/n2)), 3) AS z_stat
FROM s;

-- 4. Conversion by day of week ---------------------------------------
SELECT most_ads_day,
       SUM(CASE WHEN test_group='ad'  THEN 1 ELSE 0 END) AS ad_users,
       SUM(CASE WHEN test_group='psa' THEN 1 ELSE 0 END) AS psa_users,
       ROUND(100.0 * SUM(CASE WHEN test_group='ad'  THEN converted END)
                   / SUM(CASE WHEN test_group='ad'  THEN 1 END), 3) AS ad_cr_pct,
       ROUND(100.0 * SUM(CASE WHEN test_group='psa' THEN converted END)
                   / SUM(CASE WHEN test_group='psa' THEN 1 END), 3) AS psa_cr_pct
FROM marketing_ab
GROUP BY most_ads_day
ORDER BY CASE most_ads_day WHEN 'Monday' THEN 1 WHEN 'Tuesday' THEN 2 WHEN 'Wednesday' THEN 3
                           WHEN 'Thursday' THEN 4 WHEN 'Friday' THEN 5 WHEN 'Saturday' THEN 6 ELSE 7 END;

-- 5. Conversion by part of day ---------------------------------------
SELECT CASE WHEN most_ads_hour BETWEEN 0  AND 5  THEN '1 Night (0-5)'
            WHEN most_ads_hour BETWEEN 6  AND 11 THEN '2 Morning (6-11)'
            WHEN most_ads_hour BETWEEN 12 AND 17 THEN '3 Afternoon (12-17)'
            ELSE '4 Evening (18-23)' END AS daypart,
       ROUND(100.0 * SUM(CASE WHEN test_group='ad'  THEN converted END)
                   / SUM(CASE WHEN test_group='ad'  THEN 1 END), 3) AS ad_cr_pct,
       ROUND(100.0 * SUM(CASE WHEN test_group='psa' THEN converted END)
                   / SUM(CASE WHEN test_group='psa' THEN 1 END), 3) AS psa_cr_pct
FROM marketing_ab
GROUP BY 1
ORDER BY 1;

-- 6. Conversion by ad-exposure bucket (frequency analysis) -----------
SELECT CASE WHEN total_ads = 1    THEN '1 | 1'
            WHEN total_ads <= 5   THEN '2 | 2-5'
            WHEN total_ads <= 10  THEN '3 | 6-10'
            WHEN total_ads <= 20  THEN '4 | 11-20'
            WHEN total_ads <= 50  THEN '5 | 21-50'
            WHEN total_ads <= 100 THEN '6 | 51-100'
            ELSE '7 | >100' END AS ads_bucket,
       COUNT(*) AS users,
       ROUND(100.0 * SUM(CASE WHEN test_group='ad'  THEN converted END)
                   / SUM(CASE WHEN test_group='ad'  THEN 1 END), 3) AS ad_cr_pct,
       ROUND(100.0 * SUM(CASE WHEN test_group='psa' THEN converted END)
                   / SUM(CASE WHEN test_group='psa' THEN 1 END), 3) AS psa_cr_pct
FROM marketing_ab
GROUP BY 1
ORDER BY 1;

-- 7. Ads seen: converters vs non-converters --------------------------
SELECT converted, COUNT(*) AS users, ROUND(AVG(total_ads), 1) AS avg_ads, MAX(total_ads) AS max_ads
FROM marketing_ab
GROUP BY converted;

-- 8. Top 10 day-hour slots by ad-group conversion (min 1,000 users) --
SELECT most_ads_day, most_ads_hour, COUNT(*) AS users,
       ROUND(100.0 * AVG(converted), 2) AS cr_pct
FROM marketing_ab
WHERE test_group = 'ad'
GROUP BY most_ads_day, most_ads_hour
HAVING COUNT(*) >= 1000
ORDER BY cr_pct DESC
LIMIT 10;
