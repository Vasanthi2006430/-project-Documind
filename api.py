import os
import sqlite3
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from openai import APIError
from pydantic import BaseModel, Field

from ai import answer_question
from backend import (
    MIN_RETRIEVAL_SCORE,
    initialize_database,
    process_pdf_upload,
    save_message,
    search_chunks,
)


app = FastAPI(title="DOCUMIND API")


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    session_id: int = Field(gt=0)


@app.exception_handler(RequestValidationError)
async def request_validation_error(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    del request
    return JSONResponse(
        status_code=400,
        content={"detail": "Missing or invalid request fields.", "errors": exc.errors()},
    )


@app.get("/health")
def health() -> dict[str, bool | str]:
    try:
        initialize_database()
    except sqlite3.Error as error:
        raise HTTPException(
            status_code=503,
            detail="Database is unavailable",
        ) from error

    load_dotenv(Path(__file__).with_name(".env"))
    return {
        "status": "ok",
        "database": "ok",
        "ai_configured": bool(os.getenv("GEMINI_API_KEY")),
    }


@app.post("/ask")
def ask(request: AskRequest) -> dict[str, object]:
    passages = [
        passage
        for passage in search_chunks(request.question)
        if passage["score"] >= MIN_RETRIEVAL_SCORE
    ]
    try:
        save_message(request.session_id, "user", request.question)
        if passages:
            answer = answer_question(request.question, passages)
        else:
            answer = "I could not find that in the uploaded documents."
        save_message(request.session_id, "assistant", answer)
    except sqlite3.IntegrityError as error:
        raise HTTPException(
            status_code=400,
            detail="Invalid session_id.",
        ) from error
    except (RuntimeError, APIError) as error:
        raise HTTPException(
            status_code=503,
            detail="AI or database unavailable",
        ) from error

    return {
        "answer": answer,
        "sources": [
            {
                "page": passage["page_number"],
                "text": passage["chunk_text"],
            }
            for passage in passages
        ],
        "tool_used": None,
    }


@app.post("/upload")
async def upload(file: UploadFile = File(...)) -> dict[str, int | str]:
    try:
        document = process_pdf_upload(file.filename or "", await file.read())
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except sqlite3.Error as error:
        raise HTTPException(
            status_code=503,
            detail="Database is unavailable",
        ) from error

    return {
        "document_id": document["id"],
        "title": document["title"],
        "page_count": document["page_count"],
    }
