from pydantic import BaseModel
from typing import Optional


class ReviewCreate(BaseModel):
    pull_request_id: int


class ReviewResponse(BaseModel):
    id: int
    pull_request_id: int
    status: str
    summary: Optional[str] = None


class CodeReviewRequest(BaseModel):
    code: str
    language: str = "Python"
    filename: str = "main.py"