
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.models.review import Review
from app.models.pull_request import PullRequest
from app.schemas.review import ReviewCreate

router = APIRouter(
    prefix="/api/v1/reviews",
    tags=["Reviews"]
)


@router.get("/")
def get_reviews(db: Session = Depends(get_db)):
    return db.query(Review).all()


@router.post("/")
def create_review(
    review_data: ReviewCreate,
    db: Session = Depends(get_db)
):
    pull_request = db.query(PullRequest).filter(
        PullRequest.id == review_data.pull_request_id
    ).first()

    if not pull_request:
        raise HTTPException(
            status_code=404,
            detail="Pull Request not found"
        )

    new_review = Review(
        pull_request_id=review_data.pull_request_id,
        status="pending"
    )

    db.add(new_review)
    db.commit()
    db.refresh(new_review)

    return {
        "id": new_review.id,
        "pull_request_id": new_review.pull_request_id,
        "status": new_review.status,
        "summary": new_review.summary
    }
