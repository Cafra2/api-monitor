from dataclasses import dataclass
from datetime import datetime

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
    name: str | None = None