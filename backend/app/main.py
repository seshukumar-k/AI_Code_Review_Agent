
import traceback

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.services.ai_review import review_code as run_ai_review

from app.routers import (
    repositories,
    pull_requests,
    reviews,
    findings,
    users,
    github_webhooks
)

app = FastAPI(
    title="Revora AI",
    description="AI-powered GitHub Pull Request Code Review",
    version="1.0.0"
)

# Allow the React frontend to communicate with the backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register existing routes
app.include_router(repositories.router)
app.include_router(pull_requests.router)
app.include_router(reviews.router)
app.include_router(findings.router)
app.include_router(users.router)
app.include_router(github_webhooks.router)


class CodeReviewRequest(BaseModel):
    code: str = Field(min_length=1)
    language: str = "python"
    filename: str = "unknown"


@app.get("/")
def root():
    return {
        "message": "Revora AI API is running!"
    }


# Direct code review using the configured AI service
@app.post("/api/v1/reviews/code", tags=["Reviews"])
async def review_code_endpoint(
    request: CodeReviewRequest,
    db: Session = Depends(get_db)
):
    try:
        result = await run_ai_review(
            code=request.code,
            language=request.language,
            filename=request.filename,
            db=db
        )

        return result

    except ValueError as exc:
        traceback.print_exc()
        raise HTTPException(
            status_code=502,
            detail=str(exc)
        )

    except RuntimeError as exc:
        traceback.print_exc()
        raise HTTPException(
            status_code=503,
            detail=str(exc)
        )

    except Exception:
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail="Code review failed. Please try again."
        )
