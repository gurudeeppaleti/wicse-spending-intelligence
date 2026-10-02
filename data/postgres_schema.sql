CREATE TABLE transactions (
    transaction_id VARCHAR(16) PRIMARY KEY,
    customer_id VARCHAR(8) NOT NULL,
    card_id VARCHAR(24) NOT NULL,
    card_network VARCHAR(24) NOT NULL,
    transaction_timestamp TIMESTAMP NOT NULL,
    transaction_type VARCHAR(12) NOT NULL,
    amount_usd NUMERIC(12,2) NOT NULL,
    merchant_id VARCHAR(8) NOT NULL,
    merchant_name VARCHAR(120) NOT NULL,
    mcc SMALLINT NOT NULL,
    mcc_description VARCHAR(180) NOT NULL,
    merchant_category VARCHAR(64) NOT NULL,
    channel VARCHAR(20) NOT NULL,
    merchant_city VARCHAR(80),
    merchant_state VARCHAR(8),
    merchant_country VARCHAR(3) NOT NULL,
    is_international BOOLEAN NOT NULL,
    is_recurring BOOLEAN NOT NULL
);

CREATE INDEX idx_transactions_customer_time
ON transactions(customer_id, transaction_timestamp);

CREATE INDEX idx_transactions_customer_category
ON transactions(customer_id, merchant_category);

CREATE INDEX idx_transactions_merchant
ON transactions(merchant_id);
