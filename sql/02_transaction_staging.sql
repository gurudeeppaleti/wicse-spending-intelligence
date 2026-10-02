DROP TABLE IF EXISTS transaction_staging;

CREATE TABLE transaction_staging (
    transaction_id TEXT,
    customer_id TEXT,
    card_id TEXT,
    card_network TEXT,
    transaction_timestamp TIMESTAMP,
    transaction_type TEXT,
    amount_usd NUMERIC(12,2),
    merchant_id TEXT,
    merchant_name TEXT,
    mcc INTEGER,
    mcc_description TEXT,
    merchant_category TEXT,
    channel TEXT,
    merchant_city TEXT,
    merchant_state TEXT,
    merchant_country TEXT,
    is_international BOOLEAN,
    is_recurring BOOLEAN
);
