-- ============================================================
-- Transaction Drill-Down View
-- ============================================================

CREATE OR REPLACE VIEW customer_transaction_details AS

SELECT
    t.transaction_id,
    t.customer_id,
    t.card_id,

    t.transaction_timestamp,
    DATE_TRUNC(
        'month',
        t.transaction_timestamp
    )::date AS month,

    t.transaction_type,
    t.amount_usd,

    t.merchant_id,
    m.merchant_name,
    m.mcc,
    m.mcc_description,
    m.merchant_category,

    t.channel,
    t.merchant_city,
    t.merchant_state,
    t.merchant_country,

    t.is_international,
    t.is_recurring

FROM transactions t

JOIN merchants m
    ON t.merchant_id = m.merchant_id;
