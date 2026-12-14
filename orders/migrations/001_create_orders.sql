-- The orders table. Owned by this service; other services (billing) read it.
-- status: 'pending' until payment is captured, then 'paid'; 'refunded' after a refund.
-- Portable SQL: runs on PostgreSQL (deployments) and SQLite (tests).
CREATE TABLE IF NOT EXISTS orders (
    id           TEXT PRIMARY KEY,
    customer_id  TEXT NOT NULL,
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    currency     TEXT NOT NULL DEFAULT 'EUR',
    status       TEXT NOT NULL DEFAULT 'pending',
    created_at   TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    paid_at      TIMESTAMP,
    refunded_at  TIMESTAMP
);

CREATE INDEX IF NOT EXISTS orders_status_idx ON orders (status);
