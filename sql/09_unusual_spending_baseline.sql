-- ============================================================
-- 09_unusual_spending_baseline.sql
--
-- Purpose:
-- Build a rolling 6-month historical baseline for each
-- customer + spending category.
--
-- Important:
-- The current month is NOT included in its own baseline.
--
-- Months where the customer had activity but did not spend
-- in a specific category are treated as $0 for that category.
--
-- This is behavioral spending analysis, not fraud detection.
-- ============================================================


DROP VIEW IF EXISTS customer_category_spending_baseline;


CREATE VIEW customer_category_spending_baseline AS

WITH current_category_months AS (

    SELECT
        customer_id,
        month,
        merchant_category,
        transaction_count AS current_transaction_count,
        category_spend AS current_category_spend

    FROM customer_monthly_category_spend

),


-- ============================================================
-- Collect the customer's previous 6 active months.
--
-- customer_monthly_spend gives us the months in which the
-- customer had purchase activity.
-- ============================================================

historical_months AS (

    SELECT
        current_data.customer_id,
        current_data.month,
        current_data.merchant_category,
        current_data.current_transaction_count,
        current_data.current_category_spend,

        history_month.month AS historical_month,

        COALESCE(
            historical_category.category_spend,
            0
        ) AS historical_category_spend

    FROM current_category_months AS current_data

    JOIN customer_monthly_spend AS history_month

        ON history_month.customer_id =
           current_data.customer_id

       AND history_month.month <
           current_data.month

       AND history_month.month >=
           (
               current_data.month
               - INTERVAL '6 months'
           )

    LEFT JOIN customer_monthly_category_spend
        AS historical_category

        ON historical_category.customer_id =
           current_data.customer_id

       AND historical_category.month =
           history_month.month

       AND historical_category.merchant_category =
           current_data.merchant_category

),


-- ============================================================
-- Calculate historical statistics.
-- ============================================================

baseline_statistics AS (

    SELECT
        customer_id,
        month,
        merchant_category,

        current_transaction_count,
        current_category_spend,

        COUNT(*) AS baseline_months_available,

        COUNT(*) FILTER (
            WHERE historical_category_spend > 0
        ) AS baseline_nonzero_months,

        AVG(
            historical_category_spend
        ) AS historical_avg_spend,

        STDDEV_SAMP(
            historical_category_spend
        ) AS historical_stddev_spend,

        MIN(
            historical_category_spend
        ) AS historical_min_spend,

        MAX(
            historical_category_spend
        ) AS historical_max_spend

    FROM historical_months

    GROUP BY
        customer_id,
        month,
        merchant_category,
        current_transaction_count,
        current_category_spend

)


-- ============================================================
-- Final baseline view
-- ============================================================

SELECT
    customer_id,
    month,
    merchant_category,

    current_transaction_count,

    ROUND(
        current_category_spend,
        2
    ) AS current_category_spend,

    baseline_months_available,

    baseline_nonzero_months,

    ROUND(
        historical_avg_spend,
        2
    ) AS historical_avg_spend,

    ROUND(
        historical_stddev_spend,
        2
    ) AS historical_stddev_spend,

    ROUND(
        historical_min_spend,
        2
    ) AS historical_min_spend,

    ROUND(
        historical_max_spend,
        2
    ) AS historical_max_spend,

    ROUND(
        current_category_spend
        - historical_avg_spend,
        2
    ) AS difference_from_average,

    CASE

        WHEN historical_avg_spend = 0
        THEN NULL

        ELSE ROUND(
            current_category_spend
            / historical_avg_spend,
            2
        )

    END AS ratio_to_average,

    CASE

        WHEN historical_stddev_spend IS NULL
        THEN NULL

        WHEN historical_stddev_spend = 0
        THEN NULL

        ELSE ROUND(
            (
                current_category_spend
                - historical_avg_spend
            )
            / historical_stddev_spend,
            2
        )

    END AS z_score

FROM baseline_statistics;
