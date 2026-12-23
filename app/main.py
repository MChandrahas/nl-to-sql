import logging
from pathlib import Path

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel, Field

import psycopg

from app.agent import CannotAnswer, answer, get_model
from app.database import connect

load_dotenv()
log = logging.getLogger("uvicorn.error")
app = FastAPI(title="Natural Language to SQL")


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)


def model_dependency() -> BaseChatModel:
    try:
        return get_model()
    except Exception as e:
        log.error("Model setup failed: %s", e)
        raise HTTPException(503, "The language model is not configured. Check MODEL and its API key in .env.")


@app.get("/api/health")
def health():
    try:
        with connect() as conn:
            conn.execute("SELECT 1")
    except psycopg.Error:
        raise HTTPException(503, "Database unavailable")
    return {"status": "ok"}


@app.post("/api/ask")
def ask(body: Question, model: BaseChatModel = Depends(model_dependency)):
    try:
        return answer(body.question, model)
    except CannotAnswer as e:
        raise HTTPException(422, str(e))
    except psycopg.Error:
        log.exception("Database error")
        raise HTTPException(503, "The database is unavailable.")
    except Exception:  # provider SDKs each raise their own error types
        log.exception("Model call failed")
        raise HTTPException(502, "The language model request failed. See the server log.")


# `npm run build` output; in development Vite serves the page instead.
dist = Path(__file__).parent.parent / "frontend" / "dist"
if dist.is_dir():
    app.mount("/", StaticFiles(directory=dist, html=True))
