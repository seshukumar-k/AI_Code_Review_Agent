
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.models.pull_request import PullRequest
from app.models.repository import Repository
from app.schemas.pull_request import PullRequestCreate

router = APIRouter(
    prefix="/api/v1/pull-requests",
    tags=["Pull Requests"]
)


@router.get("/")
def get_pull_requests(db: Session = Depends(get_db)):
    return db.query(PullRequest).all()


@router.post("/")
def create_pull_request(
    pr_data: PullRequestCreate,
    db: Session = Depends(get_db)
):
    repository = db.query(Repository).filter(
        Repository.id == pr_data.repository_id
    ).first()

    if not repository:
        raise HTTPException(
            status_code=404,
            detail="Repository not found"
        )

    existing_pr = db.query(PullRequest).filter(
        PullRequest.github_pr_id == pr_data.github_pr_id
    ).first()

    if existing_pr:
        raise HTTPException(
            status_code=409,
            detail="Pull request already exists"
        )

    new_pr = PullRequest(
        repository_id=pr_data.repository_id,
        github_pr_id=pr_data.github_pr_id,
        pr_number=pr_data.pr_number,
        title=pr_data.title,
        description=pr_data.description
    )

    db.add(new_pr)
    db.commit()
    db.refresh(new_pr)

    return {
        "id": new_pr.id,
        "repository_id": new_pr.repository_id,
        "github_pr_id": new_pr.github_pr_id,
        "pr_number": new_pr.pr_number,
        "title": new_pr.title,
        "description": new_pr.description,
        "status": new_pr.status
    }
