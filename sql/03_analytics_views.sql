-- ============================================================
-- WiCSE Spending Intelligence Analytics Views
-- ============================================================


-- ------------------------------------------------------------
-- 1. Monthly spending by customer
-- ------------------------------------------------------------

CREATE OR REPLACE VIEW customer_monthly_spend AS

SELECT
    customer_id,

    DATE_TRUNC(
        'month',
        transaction_timestamp
    )::date AS month,

    COUNT(*) AS purchase_transactions,

    ROUND(
        SUM(amount_usd),
        2
    ) AS total_spend

FROM transactions

WHERE transaction_type = 'purchase'

GROUP BY
    customer_id,
    DATE_TRUNC('month', transaction_timestamp);



-- ------------------------------------------------------------
-- 2. Monthly category spending by customer
-- ------------------------------------------------------------

CREATE OR REPLACE VIEW customer_monthly_category_spend AS

SELECT
    t.customer_id,

    DATE_TRUNC(
        'month',
        t.transaction_timestamp
    )::date AS month,

    m.merchant_category,

    COUNT(*) AS transaction_count,

    ROUND(
        SUM(t.amount_usd),
        2
    ) AS category_spend

FROM transactions t

JOIN merchants m
    ON t.merchant_id = m.merchant_id

WHERE t.transaction_type = 'purchase'

GROUP BY
    t.customer_id,
    DATE_TRUNC('month', t.transaction_timestamp),
    m.merchant_category;
