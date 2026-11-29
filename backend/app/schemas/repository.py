from pydantic import BaseModel


class RepositoryCreate(BaseModel):
    github_repo_id: str
    name: str
    full_name: str
    html_url: str