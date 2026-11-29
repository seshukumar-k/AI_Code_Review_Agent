
from fastapi import FastAPI
from app.routers import (
    repositories,
    pull_requests,
    reviews,
    findings,
    users,
    github_webhooks
)

app = FastAPI(
    title="AI Code Review Agent",
    description="AI-powered GitHub Pull Request Code Review",
    version="1.0.0"
)

app.include_router(repositories.router)
app.include_router(pull_requests.router)
app.include_router(reviews.router)
app.include_router(findings.router)
app.include_router(users.router)
app.include_router(github_webhooks.router)


@app.get("/")
def root():
    return {
        "message": "AI Code Review Agent API is running!"
    }
