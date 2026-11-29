
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.models.user import User

router = APIRouter(
    prefix="/api/v1/users",
    tags=["Users"]
)


# GET: Retrieve all users
@router.get("/")
def get_users(db: Session = Depends(get_db)):
    return db.query(User).all()


# POST: Create a user
@router.post("/")
def create_user(
    github_user_id: str,
    username: str,
    email: str = None,
    avatar_url: str = None,
    db: Session = Depends(get_db)
):
    existing_user = db.query(User).filter(
        (User.github_user_id == github_user_id) |
        (User.username == username)
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="User already exists"
        )

    new_user = User(
        github_user_id=github_user_id,
        username=username,
        email=email,
        avatar_url=avatar_url
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {
        "id": new_user.id,
        "github_user_id": new_user.github_user_id,
        "username": new_user.username,
        "email": new_user.email,
        "avatar_url": new_user.avatar_url
    }
