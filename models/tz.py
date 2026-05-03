from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class TZData(BaseModel):
    goal: str
    audience: str
    features: str
    constraints: Optional[str] = None
    outcome: str


class TechnicalSpec(BaseModel):
    id: Optional[int] = None
    user_id: int
    content: str
    title: str
    created_at: datetime
    tz_data: Optional[TZData] = None
