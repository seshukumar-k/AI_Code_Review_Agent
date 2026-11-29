from pydantic import BaseModel
from typing import Optional


class UserResponse(BaseModel):
    id: int
    github_user_id: str
    username: str
    email: Optional[str] = None
    avatar_url: Optional[str] = None