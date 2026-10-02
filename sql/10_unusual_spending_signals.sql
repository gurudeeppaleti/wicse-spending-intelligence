-- ============================================================
-- 10_unusual_spending_signals.sql
--
-- Purpose:
-- Identify materially unusual customer category spending
-- relative to the customer's own recent historical behavior.
--
-- This is behavioral spending analysis.
-- It is NOT fraud detection.
-- ============================================================


DROP VIEW IF EXISTS customer_unusual_spending_signals;


CREATE VIEW customer_unusual_spending_signals AS

WITH signal_data AS (

    SELECT
        baseline.customer_id,
        baseline.month,
        baseline.merchant_category,

        baseline.current_transaction_count,
        baseline.current_category_spend,

        monthly.total_spend AS current_month_total_spend,

        baseline.baseline_months_available,
        baseline.baseline_nonzero_months,

        baseline.historical_avg_spend,
        baseline.historical_stddev_spend,
        baseline.historical_min_spend,
        baseline.historical_max_spend,

        baseline.difference_from_average,
        baseline.ratio_to_average,
        baseline.z_score,

        ROUND(
            (
                baseline.current_category_spend
                / NULLIF(monthly.total_spend, 0)
            ) * 100,
            2
        ) AS category_share_pct

    FROM customer_category_spending_baseline AS baseline

    JOIN customer_monthly_spend AS monthly
        ON monthly.customer_id =
           baseline.customer_id

       AND monthly.month =
           baseline.month
)


SELECT
    customer_id,
    month,
    merchant_category,

    current_transaction_count,
    current_category_spend,

    current_month_total_spend,

    category_share_pct,

    baseline_months_available,
    baseline_nonzero_months,

    historical_avg_spend,
    historical_stddev_spend,
    historical_min_spend,
    historical_max_spend,

    difference_from_average,
    ratio_to_average,
    z_score,

    CASE

        -- -----------------------------------------------
        -- Not enough historical evidence
        -- -----------------------------------------------

        WHEN baseline_months_available < 4
        THEN FALSE

        -- -----------------------------------------------
        -- Only flag spending above normal
        -- -----------------------------------------------

        WHEN difference_from_average <= 0
        THEN FALSE

        -- -----------------------------------------------
        -- Ignore financially small categories
        -- Category must represent at least 5% of
        -- the customer's current monthly spending.
        -- -----------------------------------------------

        WHEN category_share_pct < 5
        THEN FALSE

        -- -----------------------------------------------
        -- New category with material current spending
        -- -----------------------------------------------

        WHEN baseline_nonzero_months = 0
        THEN TRUE

        -- -----------------------------------------------
        -- Strong statistical deviation
        -- -----------------------------------------------

        WHEN z_score >= 2.0
        THEN TRUE

        -- -----------------------------------------------
        -- Large relative + absolute deviation
        -- -----------------------------------------------

        WHEN ratio_to_average >= 3.0
             AND difference_from_average >= 100
        THEN TRUE

        ELSE FALSE

    END AS is_unusual,


    CASE

        WHEN baseline_months_available < 4
        THEN 'insufficient_history'

        WHEN difference_from_average <= 0
        THEN 'not_above_normal'

        WHEN category_share_pct < 5
        THEN 'low_materiality'

        WHEN baseline_nonzero_months = 0
        THEN 'new_material_category'

        WHEN z_score >= 2.0
        THEN 'statistical_spike'

        WHEN ratio_to_average >= 3.0
             AND difference_from_average >= 100
        THEN 'relative_spike'

        ELSE 'within_normal_range'

    END AS signal_reason


FROM signal_data;
