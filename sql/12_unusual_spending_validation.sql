-- ============================================================
-- 12_unusual_spending_validation.sql
--
-- Purpose:
-- Validate unusual-spending signals across customers/months.
--
-- This script does NOT modify data.
-- It only runs validation and summary queries.
--
-- Important:
-- These signals describe behavioral spending deviations.
-- They are not fraud classifications.
-- ============================================================


-- ============================================================
-- 1. Overall signal coverage
-- ============================================================

SELECT
    COUNT(*) AS category_month_rows,

    COUNT(*) FILTER (
        WHERE is_unusual = TRUE
    ) AS unusual_category_rows,

    COUNT(
        DISTINCT (customer_id, month)
    ) AS customer_months_analyzed,

    COUNT(
        DISTINCT (customer_id, month)
    ) FILTER (
        WHERE is_unusual = TRUE
    ) AS customer_months_with_unusual_spending

FROM customer_unusual_spending_signals;


-- ============================================================
-- 2. How many unusual categories appear per eligible
--    customer-month?
--
-- Eligible means at least 4 historical months are available.
-- Includes eligible customer-months with zero unusual categories.
-- ============================================================

WITH eligible_months AS (

    SELECT DISTINCT
        customer_id,
        month

    FROM customer_unusual_spending_signals

    WHERE baseline_months_available >= 4

),

flag_counts AS (

    SELECT
        eligible.customer_id,
        eligible.month,

        COUNT(signals.merchant_category)
            FILTER (
                WHERE signals.is_unusual = TRUE
            ) AS unusual_category_count

    FROM eligible_months AS eligible

    LEFT JOIN customer_unusual_spending_signals AS signals

        ON signals.customer_id =
           eligible.customer_id

       AND signals.month =
           eligible.month

    GROUP BY
        eligible.customer_id,
        eligible.month

)

SELECT
    COUNT(*) AS eligible_customer_months,

    COUNT(*) FILTER (
        WHERE unusual_category_count > 0
    ) AS flagged_customer_months,

    ROUND(
        (
            COUNT(*) FILTER (
                WHERE unusual_category_count > 0
            )::NUMERIC
            / NULLIF(COUNT(*), 0)
        ) * 100,
        2
    ) AS flagged_customer_month_pct,

    ROUND(
        AVG(unusual_category_count),
        2
    ) AS avg_unusual_categories,

    PERCENTILE_CONT(0.50)
        WITHIN GROUP (
            ORDER BY unusual_category_count
        ) AS median_unusual_categories,

    PERCENTILE_CONT(0.95)
        WITHIN GROUP (
            ORDER BY unusual_category_count
        ) AS p95_unusual_categories,

    MAX(
        unusual_category_count
    ) AS max_unusual_categories

FROM flag_counts;


-- ============================================================
-- 3. Why signals were or were not flagged
-- ============================================================

SELECT
    signal_reason,
    is_unusual,
    COUNT(*) AS category_month_count

FROM customer_unusual_spending_signals

GROUP BY
    signal_reason,
    is_unusual

ORDER BY
    is_unusual DESC,
    category_month_count DESC;


-- ============================================================
-- 4. Categories most often identified as unusual
-- ============================================================

SELECT
    merchant_category,

    COUNT(*) AS times_flagged,

    ROUND(
        AVG(current_category_spend),
        2
    ) AS avg_current_spend,

    ROUND(
        AVG(historical_avg_spend),
        2
    ) AS avg_historical_spend,

    ROUND(
        AVG(difference_from_average),
        2
    ) AS avg_difference_from_average,

    ROUND(
        AVG(category_share_pct),
        2
    ) AS avg_month_share_pct

FROM customer_unusual_spending_signals

WHERE is_unusual = TRUE

GROUP BY
    merchant_category

ORDER BY
    times_flagged DESC,
    merchant_category;


-- ============================================================
-- 5. Sample flagged customer-months for manual review
-- ============================================================

SELECT
    customer_id,
    month,

    COUNT(*) AS unusual_category_count,

    ROUND(
        SUM(current_category_spend),
        2
    ) AS unusual_category_spend,

    ROUND(
        MAX(current_month_total_spend),
        2
    ) AS total_month_spend,

    ROUND(
        (
            SUM(current_category_spend)
            / NULLIF(
                MAX(current_month_total_spend),
                0
            )
        ) * 100,
        2
    ) AS unusual_spend_share_pct

FROM customer_unusual_spending_signals

WHERE is_unusual = TRUE

GROUP BY
    customer_id,
    month

ORDER BY
    unusual_spend_share_pct DESC,
    unusual_category_spend DESC

LIMIT 15;


-- ============================================================
-- 6. Rule integrity checks
--
-- Every result below should be 0.
-- ============================================================

SELECT
    COUNT(*) FILTER (
        WHERE is_unusual = TRUE
          AND baseline_months_available < 4
    ) AS flagged_with_insufficient_history,

    COUNT(*) FILTER (
        WHERE is_unusual = TRUE
          AND difference_from_average <= 0
    ) AS flagged_without_positive_increase,

    COUNT(*) FILTER (
        WHERE is_unusual = TRUE
          AND category_share_pct < 5
    ) AS flagged_below_materiality_threshold,

    COUNT(*) FILTER (
        WHERE is_unusual = TRUE
          AND signal_reason NOT IN (
              'new_material_category',
              'statistical_spike',
              'relative_spike'
          )
    ) AS flagged_with_invalid_reason

FROM customer_unusual_spending_signals;


-- ============================================================
-- 7. Known demo customer sanity check
--
-- Expected for C02388 / August 2026:
-- Clothing
-- Department Stores
-- ============================================================

SELECT
    customer_id,
    month,
    merchant_category,
    current_category_spend,
    historical_avg_spend,
    difference_from_average,
    ratio_to_average,
    z_score,
    category_share_pct,
    signal_reason

FROM customer_unusual_spending_signals

WHERE customer_id = 'C02388'
  AND month = DATE '2026-08-01'
  AND is_unusual = TRUE

ORDER BY
    difference_from_average DESC;
