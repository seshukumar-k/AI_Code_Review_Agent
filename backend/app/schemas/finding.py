from pydantic import BaseModel
from typing import Optional


class FindingResponse(BaseModel):
    id: int
    review_id: int
    category: str
    severity: str
    title: str
    description: str
    file_path: Optional[str] = None
    line_number: Optional[int] = None
    suggestion: Optional[str] = None
