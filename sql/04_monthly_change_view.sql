-- ============================================================
-- Customer Month-to-Month Category Change View
-- ============================================================

CREATE OR REPLACE VIEW customer_monthly_category_change AS

WITH current_month AS (
    SELECT
        customer_id,
        month,
        merchant_category,
        category_spend
    FROM customer_monthly_category_spend
),

previous_month AS (
    SELECT
        customer_id,
        (month + INTERVAL '1 month')::date AS month,
        merchant_category,
        category_spend
    FROM customer_monthly_category_spend
)

SELECT
    COALESCE(c.customer_id, p.customer_id) AS customer_id,
    COALESCE(c.month, p.month) AS month,
    COALESCE(c.merchant_category, p.merchant_category)
        AS merchant_category,

    COALESCE(p.category_spend, 0)
        AS previous_month_spend,

    COALESCE(c.category_spend, 0)
        AS current_month_spend,

    ROUND(
        COALESCE(c.category_spend, 0)
        -
        COALESCE(p.category_spend, 0),
        2
    ) AS change_usd

FROM current_month c

FULL OUTER JOIN previous_month p
    ON c.customer_id = p.customer_id
   AND c.month = p.month
   AND c.merchant_category = p.merchant_category;
