
import os

from dotenv import load_dotenv
from github import Auth, Github

load_dotenv()


def get_github_client():
    token = os.getenv("GITHUB_TOKEN")

    if not token:
        raise RuntimeError("GITHUB_TOKEN is not configured")

    auth = Auth.Token(token)
    return Github(auth=auth)


def get_github_repository(full_name: str):
    client = get_github_client()

    try:
        repository = client.get_repo(full_name)

        return {
            "github_repo_id": str(repository.id),
            "name": repository.name,
            "full_name": repository.full_name,
            "html_url": repository.html_url
        }

    finally:
        client.close()
def get_repository_pull_requests(full_name: str):
    client = get_github_client()
    try:
        repository = client.get_repo(full_name)
        return [
            {
                "github_pr_id": str(pr.id),
                "pr_number": pr.number,
                "title": pr.title,
                "description": pr.body or "",
            }
            for pr in repository.get_pulls(state="open")
        ]
    finally:
        client.close()

def get_pull_request_files(full_name: str, pr_number: int):
    client = get_github_client()
    try:
        repository = client.get_repo(full_name)
        pr = repository.get_pull(pr_number)

        return [
            {
                "filename": file.filename,
                "status": file.status,
                "patch": file.patch or ""
            }
            for file in pr.get_files()
        ]
    finally:
        client.close()