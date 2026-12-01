import os
import requests


def get_pull_request_diff():
    """
    Fetch changed code from a GitHub Pull Request.
    """

    github_token = os.getenv("GITHUB_TOKEN")
    repository = os.getenv("GITHUB_REPOSITORY")
    pr_number = os.getenv("PR_NUMBER")

    if not github_token or not repository or not pr_number:
        raise ValueError("GitHub environment variables are missing.")

    url = (
        f"https://api.github.com/repos/"
        f"{repository}/pulls/{pr_number}"
    )

    headers = {
        "Authorization": f"Bearer {github_token}",
        "Accept": "application/vnd.github.v3.diff",
        "X-GitHub-Api-Version": "2022-11-28"
    }

    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()

    return response.text


def post_review_comment(review_text):
    """
    Post the AI review as a comment on the Pull Request.
    """

    github_token = os.getenv("GITHUB_TOKEN")
    repository = os.getenv("GITHUB_REPOSITORY")
    pr_number = os.getenv("PR_NUMBER")

    if not github_token or not repository or not pr_number:
        raise ValueError("GitHub environment variables are missing.")

    url = (
        f"https://api.github.com/repos/"
        f"{repository}/issues/{pr_number}/comments"
    )

    headers = {
        "Authorization": f"Bearer {github_token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"
    }

    response = requests.post(
        url,
        headers=headers,
        json={"body": review_text},
        timeout=30
    )

    response.raise_for_status()

    return response.json()