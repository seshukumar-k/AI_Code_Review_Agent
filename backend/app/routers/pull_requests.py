
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.models.pull_request import PullRequest
from app.models.repository import Repository
from app.schemas.pull_request import PullRequestCreate
from app.services.github_client import get_repository_pull_requests
from app.services.github_client import get_pull_request_files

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
@router.post("/sync/{owner}/{repo_name}")
def sync_pull_requests(
    owner: str,
    repo_name: str,
    db: Session = Depends(get_db)
):
    full_name = f"{owner}/{repo_name}"

    repository = db.query(Repository).filter(
        Repository.full_name == full_name
    ).first()

    if not repository:
        raise HTTPException(status_code=404, detail="Repository not connected")

    try:
        prs = get_repository_pull_requests(full_name)
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))

    added = 0

    for pr in prs:
        existing = db.query(PullRequest).filter(
            PullRequest.github_pr_id == pr["github_pr_id"]
        ).first()

        if not existing:
            db.add(PullRequest(
                repository_id=repository.id,
                **pr
            ))
            added += 1

    db.commit()

    return {"message": "Pull requests synced", "total_fetched": len(prs), "added": added}
@router.get("/{pr_id}/files")
def get_pr_files(pr_id: int, db: Session = Depends(get_db)):
    pr = db.query(PullRequest).filter(
        PullRequest.id == pr_id
    ).first()

    if not pr:
        raise HTTPException(status_code=404, detail="Pull request not found")

    repository = db.query(Repository).filter(
        Repository.id == pr.repository_id
    ).first()

    try:
        files = get_pull_request_files(
            repository.full_name,
            pr.pr_number
        )
        return {"pull_request_id": pr.id, "files": files}
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))