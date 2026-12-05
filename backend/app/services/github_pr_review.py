
import logging
import re
from datetime import datetime, timezone
from pathlib import PurePosixPath

from sqlalchemy.orm import Session

from app.models.review import Review
from app.models.finding import Finding
from app.models.pull_request import PullRequest
from app.models.repository import Repository

from app.services.github_client import (
    get_pull_request_files,
    post_github_review_comment,
)
from app.services.ai_review import analyze_code


logger = logging.getLogger(__name__)


SUPPORTED_EXTENSIONS = {
    ".py", ".js", ".jsx", ".ts", ".tsx",
    ".java", ".c", ".cpp", ".h", ".cs",
    ".go", ".rs", ".php", ".rb", ".swift",
    ".kt", ".html", ".css", ".sql", ".sh",
}

IGNORED_FILES = {
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "pipfile.lock",
}


def is_reviewable_file(filename: str, patch: str) -> bool:
    path = PurePosixPath(filename)

    if path.name.lower() in IGNORED_FILES:
        return False

    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        return False

    if not patch or not patch.strip():
        return False

    return True


def extract_added_lines(patch: str):
    added_lines = []
    line_numbers = []
    current_line = None

    for line in patch.splitlines():
        if line.startswith("@@"):
            match = re.search(r"\+(\d+)(?:,(\d+))?", line)
            current_line = int(match.group(1)) if match else None
            continue

        if current_line is None:
            continue

        if line.startswith(("+++", "---", "\\")):
            continue

        if line.startswith("+"):
            added_lines.append(line[1:])
            line_numbers.append(current_line)
            current_line += 1

        elif line.startswith("-"):
            continue

        elif line.startswith(" "):
            current_line += 1

    return "\n".join(added_lines), line_numbers


def review_pull_request(pr_id: int, db: Session):

    pr = db.query(PullRequest).filter(
        PullRequest.id == pr_id
    ).first()

    if not pr:
        raise ValueError(f"Pull request {pr_id} not found")

    repository = db.query(Repository).filter(
        Repository.id == pr.repository_id
    ).first()

    if not repository:
        raise ValueError("Repository not found")

    logger.info(
        "Starting GitHub PR review: %s PR #%s",
        repository.full_name,
        pr.pr_number,
    )

    files = get_pull_request_files(
        repository.full_name,
        pr.pr_number,
    )

    if not files:
        raise ValueError("No changed files found in this pull request")

    reviewable_files = [
        file for file in files
        if is_reviewable_file(
            file.get("filename", ""),
            file.get("patch", ""),
        )
    ]

    new_review = Review(
        review_type="github_pr",
        pull_request_id=pr.id,
        status="in_progress",
        summary="GitHub pull request review started.",
        started_at=datetime.now(timezone.utc),
    )

    pending_comments = []
    total_findings = 0
    reviewed_count = 0

    try:
        db.add(new_review)
        db.flush()

        for file in reviewable_files:
            filename = file["filename"]
            patch = file.get("patch", "")

            added_code, line_numbers = extract_added_lines(patch)

            if not added_code.strip():
                logger.info("No added code to analyze in %s", filename)
                continue

            logger.info("Analyzing file: %s", filename)

            reviewed_count += 1

            findings = analyze_code(added_code)

            if not findings:
                logger.info("No issues found in %s", filename)
                continue

            for item in findings:

                local_line = item.get("line_number")
                actual_line = None

                if (
                    isinstance(local_line, int)
                    and 1 <= local_line <= len(line_numbers)
                ):
                    actual_line = line_numbers[local_line - 1]

                category = item.get("category", "Code Quality")
                severity = item.get("severity", "medium")
                title = item.get("title", "Potential issue")
                description = item.get(
                    "description",
                    "The AI detected a potential issue.",
                )
                suggestion = item.get(
                    "suggestion",
                    "Review this code.",
                )

                finding = Finding(
                    review_id=new_review.id,
                    category=category,
                    severity=severity,
                    title=title,
                    description=description,
                    file_path=filename,
                    line_number=actual_line,
                    suggestion=suggestion,
                )

                db.add(finding)

                if actual_line is not None:
                    comment = (
                        f"**{severity.upper()} - {title}**\n\n"
                        f"{description}\n\n"
                        f"**Suggestion:** {suggestion}"
                    )

                    pending_comments.append({
                        "filename": filename,
                        "line_number": actual_line,
                        "comment": comment,
                    })
                else:
                    logger.warning(
                        "Finding has no valid changed line: %s",
                        filename,
                    )

                total_findings += 1

        new_review.status = "completed"
        new_review.summary = (
            f"PR review completed. "
            f"Checked {reviewed_count} source file(s) "
            f"out of {len(files)} changed file(s), "
            f"and found {total_findings} potential issue(s)."
        )

        new_review.completed_at = datetime.now(timezone.utc)

        # Save the review and findings before posting GitHub comments.
        db.commit()
        db.refresh(new_review)

        logger.info(
            "Review saved. Findings: %s. Pending comments: %s",
            total_findings,
            len(pending_comments),
        )

    except Exception:
        db.rollback()
        logger.exception("Failed to analyze or save pull request review")
        raise

    comments_posted = 0
    comments_failed = 0

    # Post inline comments to GitHub.
    for item in pending_comments:
        try:
            post_github_review_comment(
                full_name=repository.full_name,
                pr_number=pr.pr_number,
                filename=item["filename"],
                line_number=item["line_number"],
                comment=item["comment"],
            )

            comments_posted += 1

            logger.info(
                "GitHub comment posted: %s:%s",
                item["filename"],
                item["line_number"],
            )

        except Exception:
            comments_failed += 1

            logger.exception(
                "Could not post GitHub comment: %s:%s",
                item["filename"],
                item["line_number"],
            )

    logger.info(
        "PR review finished: %s. Files reviewed: %s. "
        "Findings: %s. Comments posted: %s. Comments failed: %s.",
        repository.full_name,
        reviewed_count,
        total_findings,
        comments_posted,
        comments_failed,
    )

    return {
        "review_id": new_review.id,
        "pull_request_id": pr.id,
        "status": new_review.status,
        "files_reviewed": reviewed_count,
        "files_skipped": len(files) - reviewed_count,
        "total_findings": total_findings,
        "comments_posted": comments_posted,
        "comments_failed": comments_failed,
        "summary": new_review.summary,
    }
