CREATE TABLE IF NOT EXISTS endpoints (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    url VARCHAR(2048) NOT NULL UNIQUE,
    name VARCHAR(50),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    check_interval INT NOT NULL DEFAULT 10 CHECK (check_interval > 0)
);

CREATE TABLE IF NOT EXISTS check_results (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    endpoint_id BIGINT NOT NULL REFERENCES endpoints(id) ON DELETE CASCADE,
    status_code INT,
    latency_ms INT,
    checked_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_up BOOLEAN NOT NULL,
    error_message TEXT
);

CREATE INDEX IF NOT EXISTS check_results_endpoint_id_checked_at_idx
ON check_results (endpoint_id, checked_at DESC);


