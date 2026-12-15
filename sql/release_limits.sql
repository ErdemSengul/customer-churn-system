CREATE TABLE IF NOT EXISTS churnshield_release_limits (
    id smallint PRIMARY KEY CHECK (id=1),
    loss_limit bigint NOT NULL CHECK (loss_limit >= 0),
    revenue_limit bigint NOT NULL CHECK (revenue_limit >= 0)
);
INSERT INTO churnshield_release_limits VALUES (1,25,200000) ON CONFLICT (id) DO NOTHING;
