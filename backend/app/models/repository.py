from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


class Repository(Base):
    __tablename__ = "repositories"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    github_repo_id = Column(String, unique=True, nullable=False)
    name = Column(String, nullable=False)
    full_name = Column(String, unique=True, nullable=False)
    html_url = Column(String, nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="repositories")
    pull_requests = relationship("PullRequest", back_populates="repository")