from datetime import datetime
from typing import Any

from ninja import Schema


class TokenResponse(Schema):
    expiry: datetime | str | None
    token: str
    user: Any | None = None


class ErrorResponse(Schema):
    detail: str
