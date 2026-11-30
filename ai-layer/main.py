import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from langchain_anthropic import ChatAnthropic

load_dotenv()

app = FastAPI(title="AI Code Review Agent")


class CodeReviewRequest(BaseModel):
    code: str = Field(min_length=1)
    language: str = "python"
    filename: str = "unknown"


@app.get("/")
def home():
    return {"message": "AI Code Review Agent is running"}


@app.post("/review")
async def review_code(request: CodeReviewRequest):

    api_key = os.getenv("ANTHROPIC_API_KEY")
    model = os.getenv("ANTHROPIC_MODEL")

    if not api_key or not model:
        raise HTTPException(
            status_code=500,
            detail="Anthropic API key or model is missing"
        )

    try:
        llm = ChatAnthropic(
            model=model,
            anthropic_api_key=api_key,
            temperature=0
        )

        prompt = f"""
        Review the following code.

        Filename: {request.filename}
        Language: {request.language}

        Check for:
        1. Bugs
        2. Security vulnerabilities
        3. Code quality issues
        4. Performance improvements

        Explain each issue and suggest corrections.

        Code:
        {request.code}
        """

        response = await llm.ainvoke(prompt)

        return {"review": response.content}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))