-- ============================================================
-- Reusable Customer Monthly Insight View
-- ============================================================

CREATE OR REPLACE VIEW customer_monthly_insight AS

WITH monthly_with_previous AS (

    SELECT
        customer_id,
        month,
        total_spend,

        LAG(total_spend) OVER (
            PARTITION BY customer_id
            ORDER BY month
        ) AS previous_month_spend

    FROM customer_monthly_spend
)

SELECT
    m.customer_id,

    m.month,

    b.customer_segment,

    m.previous_month_spend,

    m.total_spend AS current_month_spend,

    ROUND(
        m.total_spend
        -
        m.previous_month_spend,
        2
    ) AS change_usd,

    ROUND(
        (
            (
                m.total_spend
                -
                m.previous_month_spend
            )
            /
            NULLIF(m.previous_month_spend, 0)
        ) * 100,
        2
    ) AS change_pct,

    b.monthly_target,

    b.target_used_pct,

    b.remaining_to_target

FROM monthly_with_previous m

JOIN customer_monthly_budget_status b
    ON m.customer_id = b.customer_id
   AND m.month = b.month;
