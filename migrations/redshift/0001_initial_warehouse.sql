-- FinOS Phase 1, Step 2: Redshift warehouse schema.
-- All financial figures are stored as deterministic data points for agent tools;
-- LLMs must synthesize only from these tables or typed Python calculations.
-- Redshift primary/unique keys are informational; enum and range validation is
-- enforced by Phase 2 Pydantic tools and ingestion pipelines.

CREATE SCHEMA IF NOT EXISTS finos;

CREATE TABLE IF NOT EXISTS finos.accounts (
    id VARCHAR(36) NOT NULL,
    user_id VARCHAR(36) NOT NULL,
    type VARCHAR(32) NOT NULL,
    institution VARCHAR(128) NOT NULL,
    balance DECIMAL(18, 2) NOT NULL,
    currency CHAR(3) NOT NULL DEFAULT 'INR',
    synced_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT accounts_pk PRIMARY KEY (id)
)
DISTSTYLE KEY
DISTKEY (user_id)
SORTKEY (user_id, type, synced_at);

CREATE TABLE IF NOT EXISTS finos.transactions (
    id VARCHAR(36) NOT NULL,
    account_id VARCHAR(36) NOT NULL,
    amount DECIMAL(18, 2) NOT NULL,
    merchant VARCHAR(256) NOT NULL,
    category VARCHAR(64) NOT NULL,
    upi_ref VARCHAR(128),
    ts TIMESTAMPTZ NOT NULL,
    is_recurring BOOLEAN NOT NULL DEFAULT FALSE,
    is_anomaly BOOLEAN NOT NULL DEFAULT FALSE,
    anomaly_score DECIMAL(6, 5) NOT NULL DEFAULT 0,
    CONSTRAINT transactions_pk PRIMARY KEY (id)
)
DISTSTYLE KEY
DISTKEY (account_id)
SORTKEY (account_id, ts);

CREATE TABLE IF NOT EXISTS finos.holdings (
    user_id VARCHAR(36) NOT NULL,
    ticker VARCHAR(32) NOT NULL,
    exchange VARCHAR(8) NOT NULL,
    quantity DECIMAL(18, 6) NOT NULL,
    avg_cost DECIMAL(18, 4) NOT NULL,
    current_price DECIMAL(18, 4) NOT NULL,
    unrealised_pnl DECIMAL(18, 2) NOT NULL,
    weight_pct DECIMAL(7, 4) NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT holdings_pk PRIMARY KEY (user_id, ticker, exchange)
)
DISTSTYLE KEY
DISTKEY (user_id)
SORTKEY (user_id, exchange, ticker);

CREATE TABLE IF NOT EXISTS finos.loans (
    id VARCHAR(36) NOT NULL,
    user_id VARCHAR(36) NOT NULL,
    type VARCHAR(32) NOT NULL,
    principal DECIMAL(18, 2) NOT NULL,
    rate DECIMAL(7, 4) NOT NULL,
    tenure_months INTEGER NOT NULL,
    emi DECIMAL(18, 2) NOT NULL,
    outstanding DECIMAL(18, 2) NOT NULL,
    next_due DATE NOT NULL,
    lender VARCHAR(128) NOT NULL,
    CONSTRAINT loans_pk PRIMARY KEY (id)
)
DISTSTYLE KEY
DISTKEY (user_id)
SORTKEY (user_id, next_due);

CREATE TABLE IF NOT EXISTS finos.goals (
    id VARCHAR(36) NOT NULL,
    user_id VARCHAR(36) NOT NULL,
    name VARCHAR(128) NOT NULL,
    target_amount DECIMAL(18, 2) NOT NULL,
    target_date DATE NOT NULL,
    current_saved DECIMAL(18, 2) NOT NULL,
    monthly_contribution DECIMAL(18, 2) NOT NULL,
    priority SMALLINT NOT NULL,
    status VARCHAR(32) NOT NULL,
    CONSTRAINT goals_pk PRIMARY KEY (id)
)
DISTSTYLE KEY
DISTKEY (user_id)
SORTKEY (user_id, status, target_date);

CREATE TABLE IF NOT EXISTS finos.tax_events (
    id VARCHAR(36) NOT NULL,
    user_id VARCHAR(36) NOT NULL,
    ticker VARCHAR(32) NOT NULL,
    buy_date DATE NOT NULL,
    sell_date DATE NOT NULL,
    buy_price DECIMAL(18, 4) NOT NULL,
    sell_price DECIMAL(18, 4) NOT NULL,
    quantity DECIMAL(18, 6) NOT NULL,
    gain_loss DECIMAL(18, 2) NOT NULL,
    type VARCHAR(8) NOT NULL,
    CONSTRAINT tax_events_pk PRIMARY KEY (id)
)
DISTSTYLE KEY
DISTKEY (user_id)
SORTKEY (user_id, sell_date, type);

CREATE TABLE IF NOT EXISTS finos.agent_runs (
    id BIGINT IDENTITY(1, 1) NOT NULL,
    run_id VARCHAR(36) NOT NULL,
    user_id VARCHAR(36) NOT NULL,
    query VARCHAR(4096) NOT NULL,
    agents_fired SUPER NOT NULL,
    tool_calls SUPER NOT NULL,
    answer VARCHAR(65535) NOT NULL,
    latency_ms INTEGER NOT NULL,
    triggered_by VARCHAR(16) NOT NULL,
    ts TIMESTAMPTZ NOT NULL,
    CONSTRAINT agent_runs_pk PRIMARY KEY (id),
    CONSTRAINT agent_runs_run_id_unique UNIQUE (run_id)
)
DISTSTYLE KEY
DISTKEY (user_id)
SORTKEY (user_id, ts);

CREATE TABLE IF NOT EXISTS finos.push_log (
    id BIGINT IDENTITY(1, 1) NOT NULL,
    user_id VARCHAR(36) NOT NULL,
    channel VARCHAR(16) NOT NULL,
    agent VARCHAR(32) NOT NULL,
    message VARCHAR(2048) NOT NULL,
    sent_at TIMESTAMPTZ NOT NULL,
    opened_at TIMESTAMPTZ,
    action_taken VARCHAR(128),
    CONSTRAINT push_log_pk PRIMARY KEY (id)
)
DISTSTYLE KEY
DISTKEY (user_id)
SORTKEY (user_id, sent_at, channel);

CREATE TABLE IF NOT EXISTS finos.schema_migrations (
    version VARCHAR(64) NOT NULL,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT SYSDATE,
    description VARCHAR(256) NOT NULL,
    CONSTRAINT schema_migrations_pk PRIMARY KEY (version)
)
DISTSTYLE ALL
SORTKEY (version);

INSERT INTO finos.schema_migrations (version, description)
SELECT '0001_initial_warehouse', 'Create initial FinOS Redshift warehouse schema'
WHERE NOT EXISTS (
    SELECT 1 FROM finos.schema_migrations WHERE version = '0001_initial_warehouse'
);
