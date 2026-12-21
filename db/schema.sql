-- Banking transfer system (CockroachDB v23.1)
-- Random UUID keys spread writes across the cluster (no sequential hotspot).

CREATE TABLE IF NOT EXISTS customers (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name       STRING NOT NULL,
    email      STRING NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS accounts (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id UUID NOT NULL REFERENCES customers (id),
    balance     DECIMAL(12,2) NOT NULL DEFAULT 0 CHECK (balance >= 0),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    INDEX (customer_id)
);

-- id has no default on purpose: the client creates it once per transfer
-- and reuses it on every retry, so the same transfer cannot be saved twice.
CREATE TABLE IF NOT EXISTS transfers (
    id           UUID PRIMARY KEY,
    from_account UUID NOT NULL REFERENCES accounts (id),
    to_account   UUID NOT NULL REFERENCES accounts (id),
    amount       DECIMAL(12,2) NOT NULL CHECK (amount > 0),
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (from_account <> to_account),
    INDEX (from_account, created_at),
    INDEX (to_account, created_at)
);
