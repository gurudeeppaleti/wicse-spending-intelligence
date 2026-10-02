-- WiCSE Credit Card Spending Intelligence Platform
-- PostgreSQL relational schema

DROP TABLE IF EXISTS transactions CASCADE;
DROP TABLE IF EXISTS merchants CASCADE;
DROP TABLE IF EXISTS cards CASCADE;
DROP TABLE IF EXISTS customers CASCADE;


-- ============================================================
-- CUSTOMERS
-- ============================================================

CREATE TABLE customers (
    customer_id TEXT PRIMARY KEY,
    home_city TEXT,
    home_state TEXT,
    country TEXT,
    customer_segment TEXT,
    monthly_spending_target_usd NUMERIC(12,2)
);


-- ============================================================
-- CARDS
-- ============================================================

CREATE TABLE cards (
    card_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL,
    card_network TEXT,
    card_product TEXT,
    is_primary BOOLEAN,

    CONSTRAINT fk_card_customer
        FOREIGN KEY (customer_id)
        REFERENCES customers(customer_id)
);


-- ============================================================
-- MERCHANTS
-- ============================================================

CREATE TABLE merchants (
    merchant_id TEXT PRIMARY KEY,
    merchant_name TEXT NOT NULL,
    mcc INTEGER,
    mcc_description TEXT,
    merchant_category TEXT NOT NULL
);


-- ============================================================
-- TRANSACTIONS
-- ============================================================

CREATE TABLE transactions (
    transaction_id TEXT PRIMARY KEY,

    customer_id TEXT NOT NULL,
    card_id TEXT NOT NULL,
    merchant_id TEXT NOT NULL,

    transaction_timestamp TIMESTAMP NOT NULL,
    transaction_type TEXT NOT NULL,

    amount_usd NUMERIC(12,2) NOT NULL,

    channel TEXT,

    merchant_city TEXT,
    merchant_state TEXT,
    merchant_country TEXT,

    is_international BOOLEAN NOT NULL DEFAULT FALSE,
    is_recurring BOOLEAN NOT NULL DEFAULT FALSE,

    CONSTRAINT fk_transaction_customer
        FOREIGN KEY (customer_id)
        REFERENCES customers(customer_id),

    CONSTRAINT fk_transaction_card
        FOREIGN KEY (card_id)
        REFERENCES cards(card_id),

    CONSTRAINT fk_transaction_merchant
        FOREIGN KEY (merchant_id)
        REFERENCES merchants(merchant_id)
);


-- ============================================================
-- INDEXES
-- These will support customer analytics later.
-- ============================================================

CREATE INDEX idx_transactions_customer
    ON transactions(customer_id);

CREATE INDEX idx_transactions_timestamp
    ON transactions(transaction_timestamp);

CREATE INDEX idx_transactions_customer_timestamp
    ON transactions(customer_id, transaction_timestamp);

CREATE INDEX idx_transactions_merchant
    ON transactions(merchant_id);

CREATE INDEX idx_merchants_category
    ON merchants(merchant_category);
