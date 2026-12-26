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
