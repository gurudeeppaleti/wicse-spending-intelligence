-- ============================================================
-- Customer Monthly Budget / Spending Target Context
-- ============================================================

CREATE OR REPLACE VIEW customer_monthly_budget_status AS

SELECT
    cms.customer_id,
    cms.month,

    c.customer_segment,

    c.monthly_spending_target_usd AS monthly_target,

    cms.total_spend,

    ROUND(
        (
            cms.total_spend
            /
            NULLIF(c.monthly_spending_target_usd, 0)
        ) * 100,
        2
    ) AS target_used_pct,

    ROUND(
        c.monthly_spending_target_usd
        -
        cms.total_spend,
        2
    ) AS remaining_to_target

FROM customer_monthly_spend cms

JOIN customers c
    ON cms.customer_id = c.customer_id;
