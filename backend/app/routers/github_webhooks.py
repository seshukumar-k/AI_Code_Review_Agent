
import os
import hmac
import hashlib
import json
import logging

from pathlib import Path

from dotenv import load_dotenv
from fastapi import APIRouter, Request, HTTPException

from app.core.database import SessionLocal
from app.models.repository import Repository
from app.models.pull_request import PullRequest
from app.services.github_pr_review import review_pull_request


# Logging configuration
logger = logging.getLogger(__name__)

# Load environment variables
ROOT_DIR = Path(__file__).resolve().parents[3]
load_dotenv(ROOT_DIR / ".env", override=True)

GITHUB_WEBHOOK_SECRET = os.getenv("GITHUB_WEBHOOK_SECRET")

router = APIRouter(
    prefix="/api/v1/webhooks",
    tags=["GitHub Webhooks"]
)


@router.post("/github")
async def github_webhook(request: Request):

    # Check webhook secret
    if not GITHUB_WEBHOOK_SECRET:
        logger.error("GitHub webhook secret is not configured")

        raise HTTPException(
            status_code=500,
            detail="GitHub webhook secret is not configured"
        )

    # Read request body
    body = await request.body()

    signature = request.headers.get("X-Hub-Signature-256")
    event = request.headers.get("X-GitHub-Event")

    if not signature or not event:
        raise HTTPException(
            status_code=400,
            detail="Missing GitHub signature or event header"
        )

    # Verify GitHub webhook signature
    expected_signature = "sha256=" + hmac.new(
        GITHUB_WEBHOOK_SECRET.encode("utf-8"),
        body,
        hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(expected_signature, signature):
        logger.warning("Invalid GitHub webhook signature")

        raise HTTPException(
            status_code=401,
            detail="Invalid GitHub webhook signature"
        )

    # Parse JSON payload
    try:
        payload = json.loads(body)

    except json.JSONDecodeError:
        raise HTTPException(
            status_code=400,
            detail="Invalid JSON payload"
        )

    # Handle ping event
    if event == "ping":
        return {
            "message": "GitHub webhook connected successfully!"
        }

    # Ignore events other than pull_request
    if event != "pull_request":
        return {
            "message": "Event ignored",
            "event": event
        }

    action = payload.get("action")

    # Process only relevant PR actions
    if action not in {"opened", "synchronize", "reopened"}:
        return {
            "message": "Pull request action ignored",
            "action": action
        }

    github_repo = payload.get("repository", {})
    github_pr = payload.get("pull_request", {})

    full_name = github_repo.get("full_name")
    github_pr_id = github_pr.get("id")
    pr_number = github_pr.get("number")

    if not full_name or not github_pr_id or not pr_number:
        raise HTTPException(
            status_code=400,
            detail="Repository or pull request information is missing"
        )

    db = SessionLocal()

    try:
        # Find registered repository
        repository = db.query(Repository).filter(
            Repository.full_name == full_name
        ).first()

        if not repository:
            logger.warning(
                "Repository %s is not registered",
                full_name
            )

            return {
                "message": "Repository is not registered in Revora AI",
                "repository": full_name
            }

        # Find existing pull request
        pr = db.query(PullRequest).filter(
            PullRequest.github_pr_id == str(github_pr_id)
        ).first()

        # Create or update pull request
        if not pr:
            pr = PullRequest(
                repository_id=repository.id,
                github_pr_id=str(github_pr_id),
                pr_number=pr_number,
                title=github_pr.get("title", "Untitled PR"),
                description=github_pr.get("body"),
                status=github_pr.get("state", "open")
            )

            db.add(pr)

        else:
            pr.title = github_pr.get("title", pr.title)
            pr.description = github_pr.get("body")
            pr.status = github_pr.get("state", "open")

        db.commit()
        db.refresh(pr)

        logger.info(
            "Starting automatic review for %s PR #%s",
            full_name,
            pr_number
        )

        # Run automatic pull request review
        result = review_pull_request(pr.id, db)

        logger.info(
            "Automatic review completed for %s PR #%s",
            full_name,
            pr_number
        )

        return {
            "message": "Automatic pull request review completed",
            "action": action,
            "repository": full_name,
            "review": result
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()

        # Print complete traceback in backend terminal
        logger.exception(
            "Automatic GitHub pull request review failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Automatic pull request review failed. Check backend logs."
        )

    finally:
        db.close()
