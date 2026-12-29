CREATE TABLE IF NOT EXISTS endpoints (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    url VARCHAR(2048) NOT NULL UNIQUE,
    name VARCHAR(50),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    check_interval INT NOT NULL DEFAULT 10 CHECK (check_interval > 0),
    is_down BOOLEAN NOT NULL DEFAULT FALSE,
    consecutive_failures INT NOT NULL DEFAULT 0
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

CREATE TABLE IF NOT EXISTS alerts (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    endpoint_id BIGINT NOT NULL REFERENCES endpoints(id) ON DELETE CASCADE,
    alert_type VARCHAR(20) NOT NULL CHECK (alert_type IN ('DOWN', 'RECOVERY')),
    message TEXT NOT NULL,
    triggered_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS check_results_endpoint_id_checked_at_idx
ON check_results (endpoint_id, checked_at DESC);

CREATE INDEX IF NOT EXISTS alerts_endpoint_id_triggered_at_idx
ON alerts (endpoint_id, triggered_at DESC);
