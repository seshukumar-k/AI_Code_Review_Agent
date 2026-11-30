
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.review import Review
from app.models.finding import Finding


async def review_code(code: str, language: str, filename: str, db: Session):

    started_at = datetime.now(timezone.utc)

    findings = []

    # Rule 1: Detect hardcoded passwords
    if "password" in code.lower() and "=" in code:
        findings.append({
            "category": "Security",
            "severity": "High",
            "title": "Possible hardcoded password",
            "description": "A password may be stored directly in the source code.",
            "suggestion": "Use environment variables or a secure secrets manager."
        })

    # Rule 2: Detect print statements
    if "print(" in code:
        findings.append({
            "category": "Code Quality",
            "severity": "Low",
            "title": "Print statement detected",
            "description": "Print statements may be useful for debugging but should be reviewed before production.",
            "suggestion": "Use a logging framework for application messages."
        })

    # Rule 3: Detect empty code
    if not code.strip():
        findings.append({
            "category": "Code Quality",
            "severity": "Medium",
            "title": "Empty code submitted",
            "description": "No code was provided for review.",
            "suggestion": "Submit valid source code."
        })

    summary = (
        f"Rule-based review completed. "
        f"Found {len(findings)} potential issue(s)."
    )

    completed_at = datetime.now(timezone.utc)

    new_review = Review(
        review_type="direct_code",
        filename=filename,
        language=language,
        status="completed",
        summary=summary,
        started_at=started_at,
        completed_at=completed_at
    )

    try:
        db.add(new_review)
        db.flush()

        saved_findings = []

        for item in findings:
            new_finding = Finding(
                review_id=new_review.id,
                category=item["category"],
                severity=item["severity"],
                title=item["title"],
                description=item["description"],
                file_path=filename,
                suggestion=item["suggestion"]
            )

            db.add(new_finding)
            saved_findings.append(item)

        db.commit()
        db.refresh(new_review)

        return {
            "review_id": new_review.id,
            "review_type": new_review.review_type,
            "status": new_review.status,
            "summary": new_review.summary,
            "findings": saved_findings
        }

    except Exception:
        db.rollback()
        raise
