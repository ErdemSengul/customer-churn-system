CREATE TABLE IF NOT EXISTS churnshield_tasks (
    id BIGSERIAL PRIMARY KEY,
    customer_id TEXT NOT NULL,
    team TEXT NOT NULL,
    action TEXT NOT NULL,
    follow_up TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    due_at TIMESTAMPTZ NOT NULL,
    completed_at TIMESTAMPTZ,
    result_note TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS churnshield_one_open
    ON churnshield_tasks(customer_id) WHERE completed_at IS NULL;
