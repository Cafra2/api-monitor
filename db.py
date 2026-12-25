import psycopg
import os
from dotenv import load_dotenv

load_dotenv()

db_url = os.environ["DATABASE_URL"]
with psycopg.connect(db_url) as conn:
    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS endpoints (
                id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                url VARCHAR(2048) NOT NULL UNIQUE,
                name VARCHAR(50),
                is_active BOOLEAN NOT NULL DEFAULT TRUE,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                check_interval INT NOT NULL DEFAULT 10 CHECK (check_interval > 0)
            );
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS check_results (
                id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                endpoint_id BIGINT NOT NULL REFERENCES endpoints(id) ON DELETE CASCADE,
                status_code INT,
                latency_ms INT,
                checked_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                is_up BOOLEAN NOT NULL,
                error_message TEXT
            );
        """)

        cur.execute("""
            CREATE INDEX IF NOT EXISTS check_results_endpoint_id_checked_at_idx
            ON check_results (endpoint_id, checked_at DESC);
        """)

        cur.execute(
            "INSERT INTO endpoints (url, name) VALUES (%s, %s) ON CONFLICT (url) DO NOTHING",
            ("https://www.facebook.com", "Facebook")
        )

        cur.execute(
            "INSERT INTO endpoints (url, name) VALUES (%s, %s) ON CONFLICT (url) DO NOTHING",
            ("https://google.com", "Google")
        )

        cur.execute(
            "INSERT INTO endpoints (url, name, is_active) VALUES (%s, %s, %b) ON CONFLICT (url) DO NOTHING",
            ("https://www.ignore-me.com", "Ignorar", False)
        )

        cur.execute("SELECT * FROM endpoints")
        rows = cur.fetchall()

        for record in rows:
            print(record)

        conn.commit()
        