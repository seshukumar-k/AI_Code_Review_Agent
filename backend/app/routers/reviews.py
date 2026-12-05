
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, selectinload
import traceback

from app.core.dependencies import get_db
from app.models.review import Review
from app.models.finding import Finding
from app.models.pull_request import PullRequest
from app.schemas.review import ReviewCreate, CodeReviewRequest
from app.services.github_pr_review import review_pull_request
from app.services.ai_review import review_code as run_code_review

router = APIRouter(
    prefix="/api/v1/reviews",
    tags=["Reviews"]
)


def format_review(review: Review):
    """Convert a review and its findings into API-friendly data."""
    return {
        "id": review.id,
        "pull_request_id": review.pull_request_id,
        "review_type": review.review_type,
        "filename": review.filename,
        "language": review.language,
        "status": review.status,
        "summary": review.summary,
        "started_at": review.started_at,
        "completed_at": review.completed_at,
        "created_at": review.created_at,
        "findings": [
            {
                "id": finding.id,
                "category": finding.category,
                "severity": finding.severity,
                "title": finding.title,
                "description": finding.description,
                "file_path": finding.file_path,
                "line_number": finding.line_number,
                "suggestion": finding.suggestion,
                "created_at": finding.created_at,
            }
            for finding in review.findings
        ],
    }


# GET ALL REVIEWS - REVIEW HISTORY
@router.get("/")
def get_reviews(db: Session = Depends(get_db)):
    reviews = (
        db.query(Review)
        .options(selectinload(Review.findings))
        .order_by(Review.id.desc())
        .all()
    )

    return [format_review(review) for review in reviews]


# GET ONE REVIEW WITH FINDINGS
@router.get("/{review_id}")
def get_review(
    review_id: int,
    db: Session = Depends(get_db)
):
    review = (
        db.query(Review)
        .options(selectinload(Review.findings))
        .filter(Review.id == review_id)
        .first()
    )

    if not review:
        raise HTTPException(
            status_code=404,
            detail="Review not found"
        )

    return format_review(review)


# CREATE A GITHUB PULL REQUEST REVIEW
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


# RUN AI CODE REVIEW
@router.post("/code")
async def create_code_review(
    review_data: CodeReviewRequest,
    db: Session = Depends(get_db)
):
    try:
        result = await run_code_review(
            code=review_data.code,
            language=review_data.language,
            filename=review_data.filename,
            db=db
        )

        return {"review": result}

    except Exception:
        traceback.print_exc()
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Code review failed. Check backend terminal."
        )


# TRIGGER GITHUB PULL REQUEST REVIEW
@router.post("/pull-request/{pr_id}")
def trigger_pr_review(
    pr_id: int,
    db: Session = Depends(get_db)
):
    try:
        return review_pull_request(pr_id, db)

    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=str(e)
        )

    except Exception:
        traceback.print_exc()
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Pull request review failed. Check backend terminal."
        )
