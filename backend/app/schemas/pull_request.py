
from pydantic import BaseModel
from typing import Optional


class PullRequestCreate(BaseModel):
    repository_id: int
    github_pr_id: str
    pr_number: int
    title: str
    description: Optional[str] = None
