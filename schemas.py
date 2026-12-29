from datetime import datetime
from typing import ClassVar

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from models import AlertType


class EndpointCreate(BaseModel):
    url: HttpUrl
    name: str | None = Field(default=None, min_length=1, max_length=50)
    is_active: bool = Field(default=True)
    check_interval: int = Field(default=10, gt=0)


class EndpointResponse(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(from_attributes=True)
    id: int
    url: str
    name: str | None
    is_active: bool
    is_down: bool
    created_at: datetime
    check_interval: int


class EndpointUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=50)
    is_active: bool | None = Field(default=None)
    check_interval: int | None = Field(default=None, gt=0)


class CheckResultResponse(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(from_attributes=True)

    check_id: int
    checked_at: datetime
    is_up: bool
    status_code: int | None
    latency_ms: int | None
    error_message: str | None


class EndpointResultsResponse(BaseModel):
    endpoint_id: int
    total_checks: int
    uptime_percentage: float | None
    avg_latency_ms: float | None
    results: list[CheckResultResponse]


class AlertResponse(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(from_attributes=True)

    id: int
    endpoint_id: int
    alert_type: AlertType
    message: str
    triggered_at: datetime
