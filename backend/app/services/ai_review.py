
import os
import json
import re
import logging
from datetime import datetime, timezone

from dotenv import load_dotenv
from anthropic import Anthropic
from sqlalchemy.orm import Session

from app.models.review import Review
from app.models.finding import Finding

load_dotenv()

logger = logging.getLogger(__name__)

MODEL = os.getenv("ANTHROPIC_MODEL", "claude-fable-5-2")


def detect_hardcoded_passwords(code: str):
    """Detect obvious hardcoded password assignments."""

    findings = []

    pattern = re.compile(
        r"""^\s*(?:password|passwd|pwd)\s*=\s*["']([^"']+)["']""",
        re.IGNORECASE
    )

    for line_number, line in enumerate(code.splitlines(), start=1):
        match = pattern.search(line)

        if not match:
            continue

        value = match.group(1).strip()

        if not value or value.lower() in {
            "none", "null", "changeme", "your_password"
        }:
            continue

        findings.append({
            "category": "Security",
            "severity": "High",
            "title": "Hardcoded password detected",
            "description": (
                "A password is written directly inside the source code. "
                "Anyone who can access this code may be able to see it."
            ),
            "suggestion": (
                "Remove the password from the source code. "
                "Store it in an environment variable and read it "
                "using os.getenv()."
            ),
            "line_number": line_number
        })

    return findings


def analyze_code(code: str, language: str = "Python"):
    api_key = os.getenv("ANTHROPIC_API_KEY")

    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY is not configured")

    client = Anthropic(api_key=api_key)

    prompt = f"""
You are an expert software security and code review engineer.

Analyze the following {language} code carefully.

Look for:
- Hardcoded passwords, API keys and secrets.
- Security vulnerabilities.
- Bugs and logical errors.
- Performance problems.
- Code quality issues.

IMPORTANT:
- A password directly assigned to a string variable is a security issue.
- Example: password = "admin123"
- Report this as a High severity security finding.
- Do not ignore obvious security problems.
- Only report issues supported by the code.
- Do not invent problems.
- Explain everything in simple English.
- Give practical fixes.

Return ONLY valid JSON in this exact format:

{{
  "findings": [
    {{
      "category": "Security",
      "severity": "High",
      "title": "Hardcoded password detected",
      "description": "A password is stored directly in the source code.",
      "suggestion": "Store the password in an environment variable.",
      "line_number": 1
    }}
  ]
}}

Severity must be Critical, High, Medium, or Low.
Line numbers must refer to the supplied code.
If there are no issues, return an empty findings array.

CODE:
{code}
"""

    response = client.messages.create(
        model=MODEL,
        max_tokens=4000,
        messages=[
            {"role": "user", "content": prompt}
        ]
    )

    text_blocks = [
        block.text
        for block in response.content
        if block.type == "text"
    ]

    if not text_blocks:
        raise RuntimeError("Claude returned no text response")

    response_text = "\n".join(text_blocks).strip()

    response_text = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        response_text
    )

    try:
        result = json.loads(response_text)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Claude returned invalid JSON: {response_text[:500]}"
        ) from exc

    findings = result.get("findings", [])

    if not isinstance(findings, list):
        raise ValueError("Claude returned an invalid findings format")

    valid_findings = []

    for item in findings:
        if not isinstance(item, dict):
            continue

        line_number = item.get("line_number")

        if (
            not isinstance(line_number, int)
            or isinstance(line_number, bool)
            or line_number < 1
            or line_number > len(code.splitlines())
        ):
            line_number = None

        valid_findings.append({
            "category": str(item.get("category", "Code Quality")),
            "severity": str(item.get("severity", "Medium")),
            "title": str(item.get("title", "Code issue")),
            "description": str(item.get("description", "")),
            "suggestion": str(item.get("suggestion", "")),
            "line_number": line_number
        })

    # Add deterministic security findings.
    static_findings = detect_hardcoded_passwords(code)

    existing_lines = {
        (item["category"], item["line_number"])
        for item in valid_findings
    }

    for item in static_findings:
        key = (item["category"], item["line_number"])

        if key not in existing_lines:
            valid_findings.append(item)

    logger.info(
        "Code analysis completed. Findings: %s",
        len(valid_findings)
    )

    return valid_findings


async def review_code(
    code: str,
    language: str,
    filename: str,
    db: Session,
    pull_request_id: int = None
):
    started_at = datetime.now(timezone.utc)

    findings = analyze_code(code, language)

    completed_at = datetime.now(timezone.utc)

    review_type = "github_pr" if pull_request_id else "direct_code"

    new_review = Review(
        review_type=review_type,
        pull_request_id=pull_request_id,
        filename=filename,
        language=language,
        status="completed",
        summary=(
            f"Code review completed. "
            f"Found {len(findings)} potential issue(s)."
        ),
        started_at=started_at,
        completed_at=completed_at
    )

    try:
        db.add(new_review)
        db.flush()

        for item in findings:
            db.add(Finding(
                review_id=new_review.id,
                category=item["category"],
                severity=item["severity"],
                title=item["title"],
                description=item["description"],
                file_path=filename,
                line_number=item["line_number"],
                suggestion=item["suggestion"]
            ))

        db.commit()
        db.refresh(new_review)

        return {
            "review_id": new_review.id,
            "review_type": new_review.review_type,
            "status": new_review.status,
            "summary": new_review.summary,
            "findings": findings
        }

    except Exception:
        db.rollback()
        logger.exception("Failed to save code review")
        raise

