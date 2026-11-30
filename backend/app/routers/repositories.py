
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.models.repository import Repository
from app.schemas.repository import RepositoryCreate
from app.services.github_client import get_github_repository


router = APIRouter(
    prefix="/api/v1/repositories",
    tags=["Repositories"]
)


# GET: Retrieve all repositories
@router.get("/")
def get_repositories(db: Session = Depends(get_db)):
    return db.query(Repository).all()


# POST: Create a new repository
@router.post("/")
def create_repository(
    repository_data: RepositoryCreate,
    db: Session = Depends(get_db)
):
    # Check whether repository already exists
    existing_repository = db.query(Repository).filter(
        (Repository.github_repo_id == repository_data.github_repo_id) |
        (Repository.full_name == repository_data.full_name)
    ).first()

    if existing_repository:
        raise HTTPException(
            status_code=409,
            detail="Repository already exists"
        )

    # Create repository
    new_repository = Repository(
        github_repo_id=repository_data.github_repo_id,
        name=repository_data.name,
        full_name=repository_data.full_name,
        html_url=repository_data.html_url
    )

    # Save to database
    db.add(new_repository)
    db.commit()
    db.refresh(new_repository)

    # Return repository details
    return {
        "id": new_repository.id,
        "github_repo_id": new_repository.github_repo_id,
        "name": new_repository.name,
        "full_name": new_repository.full_name,
        "html_url": new_repository.html_url
    }
@router.post("/connect/{owner}/{repo_name}")
def connect_github_repository(
    owner: str,
    repo_name: str,
    db: Session = Depends(get_db)
):
    full_name = f"{owner}/{repo_name}"

    try:
        repo_data = get_github_repository(full_name)
    except Exception:
        raise HTTPException(status_code=404, detail="GitHub repository not found")

    existing = db.query(Repository).filter(
        Repository.full_name == repo_data["full_name"]
    ).first()

    if existing:
        return {"message": "Repository already connected", "id": existing.id}

    new_repo = Repository(**repo_data)
    db.add(new_repo)
    db.commit()
    db.refresh(new_repo)

    return {"message": "GitHub repository connected", "id": new_repo.id}