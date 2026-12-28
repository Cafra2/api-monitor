from dataclasses import dataclass
from datetime import datetime
from typing import Literal

AlertType = Literal["DOWN", "RECOVERY"]


@dataclass(frozen=True)
class CheckResult:
    url: str
    host: str
    checked_at: datetime
    is_up: bool
    status_code: int | None = None
    latency_ms: int | None = None
    error: str | None = None


@dataclass(frozen=True)
class Endpoint:
    id: int
    url: str
    is_active: bool
    created_at: datetime
    check_interval: int
    is_down: bool
    name: str | None = None


@dataclass(frozen=True)
class CheckResultRecord:
    check_id: int
    endpoint_id: int
    checked_at: datetime
    is_up: bool
    status_code: int | None = None
    latency_ms: int | None = None
    error_message: str | None = None


@dataclass(frozen=True)
class EndpointStats:
    total_checks: int
    uptime_percentage: float | None
    avg_latency_ms: float | None


@dataclass(frozen=True)
class ActiveEndpoint:
    id: int
    url: str
    name: str | None
    check_interval: int
    is_down: bool
    consecutive_failures: int


@dataclass(frozen=True)
class AlertTransition:
    new_is_down: bool
    new_consecutive_failures: int
    alert_type: AlertType | None = None
    message: str | None = None


@dataclass(frozen=True)
class AlertRecord:
    id: int
    endpoint_id: int
    alert_type: AlertType
    message: str
    triggered_at: datetime
