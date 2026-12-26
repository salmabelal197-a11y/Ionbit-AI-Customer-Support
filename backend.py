from booking_flow import route, setup
from handoff_handler import handle_handoff
import logging
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Literal
from memory import init_memory
from database import init_db
from agent_core import run_agent
from conversation_service import (
    get_conversation,
    save_message
)

app = FastAPI(
    title="Ionbit AI Agent API",
    version="1.0.0"
)

logger = logging.getLogger("uvicorn.error")

init_db()
init_memory()


class ChatRequest(BaseModel):
    conversation_id: str
    channel: Literal["web"]
    text: str


@app.get("/")
def home():
    return {"project": "Ionbit AI Agent", "task": 4}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/chat")
def api_chat(request: ChatRequest):

    from uuid import UUID
    try:
        key=UUID(request.conversation_id)
        if key.version!=4 or str(key)!=request.conversation_id: raise ValueError()
    except ValueError:
        raise HTTPException(400,"Invalid web session")
    if not request.text.strip() or len(request.text)>3000:
        raise HTTPException(400,"Invalid message")
    return route(get_conversation("web",request.conversation_id),request.text.strip())

from pathlib import Path
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

STATIC_DIR = Path(__file__).resolve().parent / "static"

app.mount(
    "/static",
    StaticFiles(directory=str(STATIC_DIR)),
    name="static"
)

@app.get("/website")
def website():
    return FileResponse(STATIC_DIR / "index.html")

from pathlib import Path
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

STATIC_DIR = Path(__file__).resolve().parent / "static"



from telegram_webhook import router as telegram_router

app.include_router(telegram_router)

from staff_api import router as staff_router
app.include_router(staff_router)

from staff_auth import verify_staff
from fastapi import Depends

@app.get("/staff", include_in_schema=False)
def staff_dashboard(staff=Depends(verify_staff)):
    return FileResponse(
        Path(__file__).resolve().parent / "staff_dashboard.html",
        headers={"Cache-Control": "no-store"}
    )

from web_updates import router as web_updates_router

app.include_router(web_updates_router)

setup()

from submission_routes import router as submission_router
app.include_router(submission_router)
