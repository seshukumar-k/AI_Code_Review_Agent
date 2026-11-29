
import os
import hmac
import hashlib
from pathlib import Path

from dotenv import load_dotenv
from fastapi import APIRouter, Request, HTTPException

ROOT_DIR = Path(__file__).resolve().parents[3]
load_dotenv(ROOT_DIR / ".env")

GITHUB_WEBHOOK_SECRET = os.getenv("GITHUB_WEBHOOK_SECRET")

router = APIRouter(
    prefix="/api/v1/webhooks",
    tags=["GitHub Webhooks"]
)


@router.post("/github")
async def github_webhook(request: Request):

    if not GITHUB_WEBHOOK_SECRET:
        raise HTTPException(
            status_code=500,
            detail="GitHub webhook secret is not configured"
        )

    # Read the original request body
    body = await request.body()

    # Get GitHub signature
    signature = request.headers.get("X-Hub-Signature-256")
    event = request.headers.get("X-GitHub-Event")

    if not signature or not event:
        raise HTTPException(
            status_code=400,
            detail="GitHub signature or event header is missing"
        )

    # Generate expected signature
    expected_signature = "sha256=" + hmac.new(
        GITHUB_WEBHOOK_SECRET.encode("utf-8"),
        body,
        hashlib.sha256
    ).hexdigest()

    # Verify signature
    if not hmac.compare_digest(expected_signature, signature):
        raise HTTPException(
            status_code=401,
            detail="Invalid GitHub webhook signature"
        )

    # Parse payload only after verification
    import json
    payload = json.loads(body)

    if event == "ping":
        return {
            "message": "GitHub webhook connected successfully!"
        }

    if event == "pull_request":
        pull_request = payload.get("pull_request", {})

        return {
            "message": "Pull Request event received",
            "action": payload.get("action"),
            "pr_number": pull_request.get("number")
        }

    return {
        "message": "Event received",
        "event": event
    }
