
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


# GET: Retrieve all reviews
@router.get("/")
def get_reviews(db: Session = Depends(get_db)):
    return db.query(Review).order_by(Review.id.desc()).all()


# GET: Retrieve one review by ID
@router.get("/{review_id}")
def get_review(
    review_id: int,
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

    return review


# POST: Create a GitHub pull request review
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
        review_type="github_pr",
        status="pending"
    )

    db.add(new_review)
    db.commit()
    db.refresh(new_review)

    return {
        "id": new_review.id,
        "pull_request_id": new_review.pull_request_id,
        "review_type": new_review.review_type,
        "status": new_review.status,
        "summary": new_review.summary
    }
