CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user',
    credit_balance INTEGER NOT NULL DEFAULT 100 CHECK (credit_balance >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    idempotency_key TEXT UNIQUE NOT NULL,
    prompt TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('QUEUED', 'PROCESSING', 'SUCCEEDED', 'FAILED')),
    credit_cost INTEGER NOT NULL DEFAULT 10,
    attempts INTEGER NOT NULL DEFAULT 0,
    error_message TEXT,
    result_url TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE credit_ledger (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    job_id UUID REFERENCES jobs(id) ON DELETE SET NULL,
    entry_type TEXT NOT NULL CHECK (entry_type IN ('RESERVE', 'COMMIT', 'REFUND', 'TOPUP')),
    amount INTEGER NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (job_id, entry_type)
);

-- Enable Row Level Security (RLS) for multi-tenant isolation
ALTER TABLE jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE credit_ledger ENABLE ROW LEVEL SECURITY;

CREATE POLICY jobs_isolation_policy ON jobs
    USING (user_id = current_setting('app.current_user_id', true)::UUID
           OR current_setting('app.current_user_role', true) = 'admin');

CREATE POLICY ledger_isolation_policy ON credit_ledger
    USING (user_id = current_setting('app.current_user_id', true)::UUID
           OR current_setting('app.current_user_role', true) = 'admin');

-- Seed two synthetic test users (Password: TestPass123!)
INSERT INTO users (id, email, password_hash, role, credit_balance) VALUES
('11111111-1111-1111-1111-111111111111', 'alice@example.com', crypt('TestPass123!', gen_salt('bf')), 'user', 100),
('22222222-2222-2222-2222-222222222222', 'bob@example.com', crypt('TestPass123!', gen_salt('bf')), 'user', 50);
