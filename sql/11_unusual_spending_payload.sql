-- ============================================================
-- 11_unusual_spending_payload.sql
--
-- Purpose:
-- Package verified unusual-spending signals into a reusable
-- JSON payload for FastAPI and the conversational assistant.
--
-- Financial/statistical calculations remain in PostgreSQL.
-- The LLM will only explain the verified result.
--
-- This is behavioral spending analysis, NOT fraud detection.
-- ============================================================


CREATE OR REPLACE FUNCTION get_customer_unusual_spending(
    p_customer_id TEXT,
    p_month DATE
)
RETURNS JSONB
LANGUAGE SQL
STABLE
AS $$

WITH monthly AS (

    SELECT
        customer_id,
        month,
        total_spend

    FROM customer_monthly_spend

    WHERE customer_id = p_customer_id
      AND month = p_month
),


-- ============================================================
-- Only verified unusual signals
-- ============================================================

signals AS (

    SELECT
        customer_id,
        month,
        merchant_category,

        current_transaction_count,
        current_category_spend,

        historical_avg_spend,
        historical_stddev_spend,

        difference_from_average,
        ratio_to_average,
        z_score,

        category_share_pct,

        baseline_months_available,
        baseline_nonzero_months,

        signal_reason

    FROM customer_unusual_spending_signals

    WHERE customer_id = p_customer_id
      AND month = p_month
      AND is_unusual = TRUE
),


-- ============================================================
-- Aggregate signal summary
-- ============================================================

signal_summary AS (

    SELECT
        COUNT(*) AS unusual_category_count,

        COALESCE(
            SUM(current_category_spend),
            0
        ) AS unusual_category_spend

    FROM signals
),


-- ============================================================
-- Build signal JSON array
-- ============================================================

signal_json AS (

    SELECT

        COALESCE(

            JSONB_AGG(

                JSONB_BUILD_OBJECT(
                    'category',
                    merchant_category,

                    'current_spend',
                    current_category_spend,

                    'historical_average',
                    historical_avg_spend,

                    'difference_from_average',
                    difference_from_average,

                    'ratio_to_average',
                    ratio_to_average,

                    'z_score',
                    z_score,

                    'category_share_pct',
                    category_share_pct,

                    'transaction_count',
                    current_transaction_count,

                    'baseline_months_available',
                    baseline_months_available,

                    'baseline_nonzero_months',
                    baseline_nonzero_months,

                    'signal_reason',
                    signal_reason
                )

                ORDER BY difference_from_average DESC
            ),

            '[]'::JSONB

        ) AS unusual_categories

    FROM signals
)


-- ============================================================
-- Final payload
-- ============================================================

SELECT

    JSONB_BUILD_OBJECT(

        'customer_id',
        monthly.customer_id,

        'month',
        monthly.month,

        'summary',

        JSONB_BUILD_OBJECT(

            'current_month_spend',
            ROUND(
                monthly.total_spend,
                2
            ),

            'unusual_category_count',
            signal_summary.unusual_category_count,

            'unusual_category_spend',
            ROUND(
                signal_summary.unusual_category_spend,
                2
            ),

            'unusual_spend_share_pct',

            CASE

                WHEN monthly.total_spend = 0
                THEN 0

                ELSE ROUND(
                    (
                        signal_summary.unusual_category_spend
                        / monthly.total_spend
                    ) * 100,
                    2
                )

            END
        ),

        'unusual_categories',
        signal_json.unusual_categories
    )

FROM monthly

CROSS JOIN signal_summary

CROSS JOIN signal_json;

$$;
