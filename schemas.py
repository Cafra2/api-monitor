from pydantic import BaseModel, HttpUrl, Field, ConfigDict
from datetime import datetime, timezone

class EndpointCreate(BaseModel):
    url: HttpUrl
    name: str | None = Field(default=None, min_length=1, max_length=50)
    is_active: bool = Field(default=True)
    check_interval: int = Field(default=10, gt=0)

class EndpointResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    url: str
    name: str | None
    is_active: bool
    created_at: datetime
    check_interval: int

class EndpointUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=50)
    is_active: bool | None = Field(default=None)
    check_interval: int | None = Field(default=None, gt=0)