from pydantic import BaseModel, Field, HttpUrl, field_validator
from typing import Optional, List
import re

SHORTCODE_REGEX = re.compile(r"^[A-Za-z0-9]{3,32}$")

class CreateShortURLRequest(BaseModel):
    url: HttpUrl = Field(..., description="Original long URL to shorten")  # validates http/https
    validity: Optional[int] = Field(None, ge=1, le=60*24*365, description="Minutes before expiry. Defaults to 30 if omitted.")
    shortcode: Optional[str] = Field(None, description="Optional custom shortcode (alphanumeric 3-32)")

    @field_validator("shortcode")
    @classmethod
    def validate_shortcode(cls, v):
        if v is None:
            return v
        if not SHORTCODE_REGEX.match(v):
            raise ValueError("shortcode must be alphanumeric and 3-32 chars long")
        return v

class CreateShortURLResponse(BaseModel):
    shortLink: str
    expiry: str

class ClickData(BaseModel):
    timestamp: str
    referrer: Optional[str]
    geo: Optional[str]

class StatsResponse(BaseModel):
    shortcode: str
    shortLink: str
    originalUrl: str
    createdAt: str
    expiry: str
    validMinutes: int
    clicks: int
    clickData: List[ClickData]
