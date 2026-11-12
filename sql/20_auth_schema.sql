-- ============================================================
-- Authentication Schema
-- Spending Intelligence Platform
--
-- Adds real application users without modifying
-- existing customers/cards/transactions data.
-- ============================================================


-- ============================================================
-- USERS
-- ============================================================

CREATE TABLE IF NOT EXISTS users (
    user_id BIGSERIAL PRIMARY KEY,

    customer_id TEXT NOT NULL UNIQUE,

    username TEXT NOT NULL UNIQUE,

    email TEXT NOT NULL UNIQUE,

    password_hash TEXT NOT NULL,

    first_name TEXT,
    last_name TEXT,

    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    email_verified BOOLEAN NOT NULL DEFAULT FALSE,

    failed_login_attempts INTEGER NOT NULL DEFAULT 0,

    locked_until TIMESTAMPTZ,

    last_login_at TIMESTAMPTZ,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_user_customer
        FOREIGN KEY (customer_id)
        REFERENCES customers(customer_id)
        ON DELETE CASCADE
);


-- ============================================================
-- LOGIN / REMEMBER-ME SESSIONS
--
-- Store only HASHED session tokens here.
-- Never store the raw token.
-- ============================================================

CREATE TABLE IF NOT EXISTS auth_sessions (
    session_id BIGSERIAL PRIMARY KEY,

    user_id BIGINT NOT NULL,

    token_hash TEXT NOT NULL UNIQUE,

    remember_me BOOLEAN NOT NULL DEFAULT FALSE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    expires_at TIMESTAMPTZ NOT NULL,

    revoked_at TIMESTAMPTZ,

    last_used_at TIMESTAMPTZ,

    CONSTRAINT fk_session_user
        FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE
);


-- ============================================================
-- PASSWORD RESET TOKENS
--
-- Used later by "Forgot password?"
-- Only store HASHED reset tokens.
-- ============================================================

CREATE TABLE IF NOT EXISTS password_reset_tokens (
    reset_id BIGSERIAL PRIMARY KEY,

    user_id BIGINT NOT NULL,

    token_hash TEXT NOT NULL UNIQUE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    expires_at TIMESTAMPTZ NOT NULL,

    used_at TIMESTAMPTZ,

    CONSTRAINT fk_reset_user
        FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE
);


-- ============================================================
-- ACCOUNT RECOVERY REQUESTS
--
-- Useful for:
--   - Forgot username
--   - Forgot password
--   - Support/account access requests
-- ============================================================

CREATE TABLE IF NOT EXISTS account_recovery_requests (
    recovery_id BIGSERIAL PRIMARY KEY,

    email TEXT NOT NULL,

    recovery_type TEXT NOT NULL,

    status TEXT NOT NULL DEFAULT 'requested',

    requested_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    completed_at TIMESTAMPTZ,

    CONSTRAINT valid_recovery_type
        CHECK (
            recovery_type IN (
                'forgot_username',
                'forgot_password',
                'support'
            )
        )
);


-- ============================================================
-- INDEXES
-- ============================================================

CREATE INDEX IF NOT EXISTS idx_users_email
    ON users(email);

CREATE INDEX IF NOT EXISTS idx_users_username
    ON users(username);

CREATE INDEX IF NOT EXISTS idx_users_customer
    ON users(customer_id);

CREATE INDEX IF NOT EXISTS idx_auth_sessions_user
    ON auth_sessions(user_id);

CREATE INDEX IF NOT EXISTS idx_auth_sessions_token
    ON auth_sessions(token_hash);

CREATE INDEX IF NOT EXISTS idx_password_reset_user
    ON password_reset_tokens(user_id);

CREATE INDEX IF NOT EXISTS idx_recovery_email
    ON account_recovery_requests(email);
