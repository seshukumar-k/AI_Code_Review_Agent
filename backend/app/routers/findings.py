
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.models.finding import Finding
from app.models.review import Review

router = APIRouter(
    prefix="/api/v1/findings",
    tags=["Findings"]
)


# GET: Retrieve all findings
@router.get("/")
def get_findings(db: Session = Depends(get_db)):
    return db.query(Finding).all()


# POST: Create a finding
@router.post("/")
def create_finding(
    review_id: int,
    category: str,
    severity: str,
    title: str,
    description: str,
    file_path: str = None,
    line_number: int = None,
    suggestion: str = None,
    db: Session = Depends(get_db)
):
    review = db.query(Review).filter(
        Review.id == review_id
    ).first()

    if not review:
        raise HTTPException(
            status_code=404,
            detail="Review not found"
        )

    new_finding = Finding(
        review_id=review_id,
        category=category,
        severity=severity,
        title=title,
        description=description,
        file_path=file_path,
        line_number=line_number,
        suggestion=suggestion
    )

    db.add(new_finding)
    db.commit()
    db.refresh(new_finding)

    return {
        "id": new_finding.id,
        "review_id": new_finding.review_id,
        "category": new_finding.category,
        "severity": new_finding.severity,
        "title": new_finding.title,
        "description": new_finding.description,
        "file_path": new_finding.file_path,
        "line_number": new_finding.line_number,
        "suggestion": new_finding.suggestion
    }
