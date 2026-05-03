from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class UserCreate(BaseModel):
    user_id: int
    username: Optional[str] = None
    first_name: Optional[str] = None


class User(BaseModel):
    user_id: int
    username: Optional[str] = None
    first_name: Optional[str] = None
    first_seen: datetime
    last_activity: datetime
    total_tzs: int = 0
