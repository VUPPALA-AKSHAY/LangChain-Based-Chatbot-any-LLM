"""FastAPI application: chat endpoints and static UI."""
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from .chat_chain import reply
from .settings import MODEL, WINDOW
from .cloudflare_client import ChatError
from .models import Message

app = FastAPI(title="Folio")


@app.get("/api/config")
def config():
    return {"model": MODEL, "window": WINDOW}


@app.post("/api/chat")
def chat(message: Message):
    try:
        return {"answer": reply(message.question, message.turns)}
    except ChatError as exc:
        raise HTTPException(exc.status, str(exc)) from exc


app.mount("/", StaticFiles(directory=Path(__file__).resolve().parents[2] / "frontend", html=True))
