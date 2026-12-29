from collections.abc import Callable
from datetime import UTC, datetime

import httpx
import pytest

import models
from checker import check_url, evaluate_alert


def make_active_endpoint(
    consecutive_failures: int = 0,
    is_down: bool = False,
    id: int = 1,
    url: str = "https://example.com",
    name: str | None = None,
    check_interval: int = 5,
) -> models.ActiveEndpoint:
    return models.ActiveEndpoint(
        id=id,
        url=url,
        name=name,
        check_interval=check_interval,
        is_down=is_down,
        consecutive_failures=consecutive_failures,
    )


date = datetime.now(UTC)


def make_check_result(
    url: str = "https://example.com",
    host: str = "example.com",
    is_up: bool = True,
    checked_at: datetime = date,
    status_code: int | None = None,
    latency_ms: int | None = None,
    error: str | None = None,
) -> models.CheckResult:
    return models.CheckResult(
        url=url,
        host=host,
        checked_at=checked_at,
        is_up=is_up,
        status_code=status_code,
        latency_ms=latency_ms,
        error=error,
    )


@pytest.mark.parametrize(
    ("initial_failures", "expected_failures"),
    [
        (0, 1),
        (1, 2),
    ],
)
def test_evaluate_alert_failure_increments_counter_without_alert(
    initial_failures: int,
    expected_failures: int,
) -> None:
    result = make_check_result(host="Error_host", is_up=False)
    endpoint = make_active_endpoint(
        consecutive_failures=initial_failures,
        is_down=False,
    )

    new_evaluation = evaluate_alert(endpoint=endpoint, result=result, threshold=3)

    assert new_evaluation.new_consecutive_failures == expected_failures
    assert new_evaluation.new_is_down is False
    assert new_evaluation.alert_type is None


def test_reaching_threshold_triggers_alert() -> None:
    result = make_check_result(host="Error_host", is_up=False)
    endpoint = make_active_endpoint(consecutive_failures=2, is_down=False)

    new_evaluation = evaluate_alert(endpoint=endpoint, result=result, threshold=3)

    assert new_evaluation.new_consecutive_failures == 3
    assert new_evaluation.new_is_down is True
    assert new_evaluation.alert_type == "DOWN"
    assert new_evaluation.message is not None


def test_already_down_does_not_trigger_duplicate_alert() -> None:
    result = make_check_result(host="Error_host", is_up=False)
    endpoint = make_active_endpoint(consecutive_failures=3, is_down=True)

    new_evaluation = evaluate_alert(endpoint=endpoint, result=result, threshold=3)

    assert new_evaluation.new_consecutive_failures == 4
    assert new_evaluation.new_is_down is True
    assert new_evaluation.alert_type is None


def test_recovery_when_down_triggers_recovery_alert() -> None:
    result = make_check_result(host="Error_host", is_up=True)
    endpoint = make_active_endpoint(consecutive_failures=4, is_down=True)

    new_evaluation = evaluate_alert(endpoint=endpoint, result=result, threshold=3)

    assert new_evaluation.new_consecutive_failures == 0
    assert new_evaluation.new_is_down is False
    assert new_evaluation.alert_type == "RECOVERY"
    assert new_evaluation.message is not None


def test_up_after_partial_failures_resets_counter_without_alert() -> None:
    result = make_check_result(host="Error_host", is_up=True)
    endpoint = make_active_endpoint(consecutive_failures=2, is_down=False)

    new_evaluation = evaluate_alert(endpoint=endpoint, result=result, threshold=3)

    assert new_evaluation.new_consecutive_failures == 0
    assert new_evaluation.new_is_down is False
    assert new_evaluation.alert_type is None


def make_mock_client(
    handler: Callable[[httpx.Request], httpx.Response],
) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


@pytest.mark.parametrize(
    ("status_code", "expected_is_up"),
    [
        (200, True),
        (204, True),
        (404, False),
        (500, False),
    ],
)
def test_check_url_http_statuses(status_code: int, expected_is_up: bool) -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code=status_code, stream=httpx.ByteStream(b""))

    with make_mock_client(handler) as client:
        result = check_url(client, "https://example.com/health")

    assert result.is_up is expected_is_up
    assert result.status_code == status_code
    assert result.host == "example.com"
    assert result.error is None
    assert result.latency_ms is not None
    assert result.latency_ms >= 0


def test_check_url_timeout_returns_down_result() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.TimeoutException("timed out", request=request)

    with make_mock_client(handler) as client:
        result = check_url(client, "https://slow.example.com")

    assert result.is_up is False
    assert result.status_code is None
    assert result.latency_ms is None
    assert result.host == "slow.example.com"
    assert result.error is not None
    assert "Timeout" in result.error


def test_check_url_connect_error_returns_down_result() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("DNS lookup failed", request=request)

    with make_mock_client(handler) as client:
        result = check_url(client, "https://broken.example.com")

    assert result.is_up is False
    assert result.status_code is None
    assert result.latency_ms is None
    assert result.host == "broken.example.com"
    assert result.error is not None
    assert "Connection error" in result.error
