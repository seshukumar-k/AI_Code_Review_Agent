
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


def post_github_review_comment(
    full_name: str,
    pr_number: int,
    filename: str,
    line_number: int,
    comment: str
):
    client = get_github_client()

    try:
        repository = client.get_repo(full_name)
        pull_request = repository.get_pull(pr_number)

        commit = repository.get_commit(pull_request.head.sha)

        pull_request.create_review_comment(
            body=comment,
            commit=commit,
            path=filename,
            line=line_number,
            side="RIGHT"
        )

        return {
            "success": True,
            "filename": filename,
            "line_number": line_number
        }

    finally:
        client.close()
