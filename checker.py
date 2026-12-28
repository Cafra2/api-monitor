import time
from datetime import UTC, datetime

import httpx

import db
import models
import notifier


def _build_error_result(url: str, host: str, error_msg: str) -> models.CheckResult:
    result = models.CheckResult(
        url=url, host=host, checked_at=datetime.now(UTC), is_up=False, error=error_msg
    )
    return result


def check_url(client: httpx.Client, url: str) -> models.CheckResult:
    try:
        result = client.get(url)
        result_dataclass = models.CheckResult(
            url=str(result.url),
            host=result.url.host,
            checked_at=datetime.now(UTC),
            is_up=200 <= result.status_code < 300,
            status_code=result.status_code,
            latency_ms=int(result.elapsed.total_seconds() * 1000),
            error=None,
        )
        return result_dataclass

    except httpx.TimeoutException as exc:
        return _build_error_result(
            url, exc.request.url.host, f"Timeout al conectar con {exc.request.url.host}"
        )

    except httpx.ConnectError as exc:
        # Fallo de DNS, conexión rechazada o sin internet
        return _build_error_result(
            url,
            exc.request.url.host,
            f"Error de conexión con {exc.request.url.host}: {exc}",
        )

    except httpx.RequestError as exc:
        # Cualquier otro error de red en httpx
        return _build_error_result(
            url,
            exc.request.url.host,
            f"Error inesperado de red en {exc.request.url.host}: {exc}",
        )


def print_results(result: models.CheckResult) -> None:
    print(result.host)
    print(result.status_code)
    if not (result.is_up):
        print("The host is not up.")
    if result.error:
        print(result.error)
    print(f"Checked at: {result.checked_at}")
    if result.latency_ms is not None:
        print(f"Elapsed: {result.latency_ms}ms")
    print("------------------------------------------------------------------------")


FAILURE_THRESHOLD = 3


def evaluate_alert(
    endpoint: models.ActiveEndpoint,
    result: models.CheckResult,
    threshold: int = FAILURE_THRESHOLD,
) -> models.AlertTransition:
    if not result.is_up:
        new_failures = endpoint.consecutive_failures + 1

        if not endpoint.is_down and new_failures >= threshold:
            reason = result.error or f"HTTP {result.status_code}"
            return models.AlertTransition(
                new_is_down=True,
                new_consecutive_failures=new_failures,
                alert_type="DOWN",
                message=f"Endpoint down after {new_failures} consecutive failures ({reason})",
            )

        return models.AlertTransition(
            new_is_down=endpoint.is_down,
            new_consecutive_failures=new_failures,
        )

    # Si llegó acá, result.is_up == True
    if endpoint.is_down:
        return models.AlertTransition(
            new_is_down=False,
            new_consecutive_failures=0,
            alert_type="RECOVERY",
            message=f"""Endpoint recovered (HTTP {result.status_code},
                                         {result.latency_ms}ms)""",
        )

    return models.AlertTransition(
        new_is_down=False,
        new_consecutive_failures=0,
    )


if __name__ == "__main__":
    try:
        with httpx.Client(follow_redirects=True, timeout=5.0) as client:
            while True:
                with db.get_connection() as conn:
                    urls = db.get_active_endpoints(conn)
                    for endpoint in urls:
                        result = check_url(client, endpoint.url)
                        print_results(result)
                        db.save_check_result(conn, endpoint.id, result)

                        transition = evaluate_alert(endpoint, result)

                        # 1. Evitá hacer un UPDATE inútil si ya estaba sano y sigue sano
                        state_changed = (
                            transition.new_is_down != endpoint.is_down
                            or transition.new_consecutive_failures
                            != endpoint.consecutive_failures
                        )
                        if state_changed:
                            db.apply_alert_transition(conn, endpoint.id, transition)

                        # 2. Notificá SIEMPRE después del commit a Postgres
                        if (
                            transition.alert_type is not None
                            and transition.message is not None
                        ):
                            display_name = endpoint.name or endpoint.url
                            notifier.send_alert(
                                endpoint_name=display_name,
                                url=endpoint.url,
                                alert_type=transition.alert_type,
                                message=transition.message,
                            )
                time.sleep(10)
    except KeyboardInterrupt:
        print("\nStopped by user.")
