import os

import psycopg
from dotenv import load_dotenv
from psycopg import sql
from psycopg.rows import class_row

import models

load_dotenv()
db_url = os.environ["DATABASE_URL"]


def init_db(conn: psycopg.Connection) -> bool:
    with conn.cursor() as cur:
        cur.execute("""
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
        """)

        cur.execute("""
            ALTER TABLE endpoints
                ADD COLUMN IF NOT EXISTS is_down BOOLEAN NOT NULL DEFAULT FALSE,
                ADD COLUMN IF NOT EXISTS consecutive_failures INT NOT NULL DEFAULT 0;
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
            CREATE TABLE IF NOT EXISTS alerts (
                id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                endpoint_id BIGINT NOT NULL REFERENCES endpoints(id) ON DELETE CASCADE,
                alert_type VARCHAR(20) NOT NULL CHECK (alert_type IN ('DOWN', 'RECOVERY')),
                message TEXT NOT NULL,
                triggered_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            );
        """)

        cur.execute("""
            CREATE INDEX IF NOT EXISTS alerts_endpoint_id_triggered_at_idx
            ON alerts (endpoint_id, triggered_at DESC);
        """)

        cur.execute("""
            CREATE INDEX IF NOT EXISTS check_results_endpoint_id_checked_at_idx
            ON check_results (endpoint_id, checked_at DESC);
        """)

        conn.commit()
        return True


def seed_db(conn: psycopg.Connection) -> None:
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO endpoints (url, name) VALUES (%s, %s) ON CONFLICT (url) DO NOTHING",
            ("https://www.facebook.com", "Facebook"),
        )

        cur.execute(
            "INSERT INTO endpoints (url, name) VALUES (%s, %s) ON CONFLICT (url) DO NOTHING",
            ("https://google.com", "Google"),
        )

        cur.execute(
            "INSERT INTO endpoints (url, name, is_active) VALUES (%s, %s, %s) ON CONFLICT (url) DO NOTHING",
            ("https://www.ignore-me.com", "Ignorar", False),
        )

        cur.execute("SELECT * FROM endpoints")
        rows = cur.fetchall()

        for record in rows:
            print(record)

        conn.commit()


def get_connection() -> psycopg.Connection:
    return psycopg.connect(db_url)


def get_active_endpoints(conn: psycopg.Connection) -> list[models.ActiveEndpoint]:
    with conn.cursor(row_factory=class_row(models.ActiveEndpoint)) as cur:
        cur.execute("""SELECT id, url, name,
                              check_interval,
                              is_down,
                              consecutive_failures
                       FROM endpoints
                       WHERE is_active = TRUE
                       ORDER BY id ASC
                       """)
        urls = cur.fetchall()
        return urls


def save_check_result(
    conn: psycopg.Connection, endpoint_id: int, result: models.CheckResult
) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """INSERT INTO check_results
        (endpoint_id, status_code, latency_ms, checked_at, is_up, error_message)
        VALUES (%s, %s, %s, %s, %s, %s)""",
            (
                endpoint_id,
                result.status_code,
                result.latency_ms,
                result.checked_at,
                result.is_up,
                result.error,
            ),
        )
        conn.commit()


def get_all_endpoints(conn: psycopg.Connection) -> list[models.Endpoint]:
    with conn.cursor(row_factory=class_row(models.Endpoint)) as cur:
        cur.execute("""SELECT id, url, name, is_active,
                              created_at, check_interval, is_down
                       FROM endpoints ORDER BY id ASC""")
        all_endpoints = cur.fetchall()
        return all_endpoints


def create_endpoint(
    conn: psycopg.Connection,
    url: str,
    name: str | None,
    is_active: bool,
    check_interval: int,
) -> models.Endpoint | None:
    with conn.cursor(row_factory=class_row(models.Endpoint)) as cur:
        cur.execute(
            """INSERT INTO endpoints (url, name, is_active, check_interval)
                       VALUES (%s, %s, %s, %s) ON CONFLICT (url) DO NOTHING
                       RETURNING id, url, name, is_active,
                                 created_at, check_interval, is_down""",
            (url, name, is_active, check_interval),
        )
        endpoint = cur.fetchone()
        if endpoint is None:
            return None
        conn.commit()
        return endpoint


def delete_endpoint(conn: psycopg.Connection, endpoint_id: int) -> int:
    with conn.cursor() as cur:
        cur.execute("DELETE FROM endpoints WHERE id = %s", (endpoint_id,))

        conn.commit()
        return cur.rowcount


def update_endpoint(
    conn: psycopg.Connection,
    endpoint_id: int,
    updates: dict[str, object],
) -> models.Endpoint | None:
    # Arma la lista: ["name" = %s, "is_active" = %s]
    assignments = [
        sql.SQL("{} = {}").format(sql.Identifier(col), sql.Placeholder())
        for col in updates
    ]

    query = sql.SQL("""
        UPDATE endpoints
        SET {fields}
        WHERE id = %s
        RETURNING id, url, name, is_active, created_at, check_interval, is_down
    """).format(fields=sql.SQL(", ").join(assignments))

    # Los valores en el mismo orden + el endpoint_id al final para el WHERE
    values = [*updates.values(), endpoint_id]

    with conn.cursor(row_factory=class_row(models.Endpoint)) as cur:
        cur.execute(query, values)
        endpoint = cur.fetchone()
        conn.commit()
        return endpoint


def endpoint_exists(conn: psycopg.Connection, endpoint_id: int) -> bool:
    with conn.cursor() as cur:
        cur.execute("SELECT 1 FROM endpoints WHERE id = %s", (endpoint_id,))
        return cur.fetchone() is not None


def get_last_results(
    conn: psycopg.Connection, endpoint_id: int, limit: int
) -> list[models.CheckResultRecord]:
    with conn.cursor(row_factory=class_row(models.CheckResultRecord)) as cur:
        cur.execute(
            """
                    SELECT id AS check_id, endpoint_id, checked_at, is_up,
                           status_code, latency_ms, error_message
                    FROM check_results
                    WHERE endpoint_id = %s
                    ORDER BY checked_at DESC
                    LIMIT %s
                    """,
            (endpoint_id, limit),
        )
        results_list = cur.fetchall()

        return results_list


def get_endpoint_stats(
    conn: psycopg.Connection, endpoint_id: int
) -> models.EndpointStats:
    with conn.cursor(row_factory=class_row(models.EndpointStats)) as cur:
        cur.execute(
            """
            SELECT
                COUNT(*) AS total_checks,
                ROUND(
                    (COUNT(*) FILTER (WHERE is_up) * 100.0) / NULLIF(COUNT(*), 0),
                    2
                )::float AS uptime_percentage,
                ROUND(AVG(latency_ms), 2)::float AS avg_latency_ms
            FROM check_results
            WHERE endpoint_id = %s
            """,
            (endpoint_id,),
        )
        stats = cur.fetchone()
        if stats is None:
            raise RuntimeError("Stats query returned no rows")
        return stats


def apply_alert_transition(
    conn: psycopg.Connection,
    endpoint_id: int,
    transition: models.AlertTransition,
) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE endpoints
            SET is_down = %s, consecutive_failures = %s
            WHERE id = %s
            """,
            (transition.new_is_down, transition.new_consecutive_failures, endpoint_id),
        )

        if transition.alert_type is not None and transition.message is not None:
            cur.execute(
                """
                INSERT INTO alerts (endpoint_id, alert_type, message)
                VALUES (%s, %s, %s)
                """,
                (endpoint_id, transition.alert_type, transition.message),
            )

    conn.commit()


def get_endpoint_alerts(
    conn: psycopg.Connection,
    endpoint_id: int,
    limit: int,
) -> list[models.AlertRecord]:
    with conn.cursor(row_factory=class_row(models.AlertRecord)) as cur:
        cur.execute(
            """
            SELECT id, endpoint_id, alert_type, message, triggered_at
            FROM alerts
            WHERE endpoint_id = %s
            ORDER BY triggered_at DESC
            LIMIT %s
            """,
            (endpoint_id, limit),
        )
        return cur.fetchall()
