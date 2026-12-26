from booking_flow import route, setup
from handoff_handler import handle_handoff
import os
import secrets
from fastapi import APIRouter, Request, HTTPException
from dotenv import load_dotenv
from telegram_adapter import (
    send_telegram,
    welcome_keyboard,
    callback_text,
    answer_callback
)
from conversation_service import (
    get_conversation,
    save_message
)
from agent_core import run_agent
from starlette.concurrency import run_in_threadpool

load_dotenv()

router = APIRouter()

SECRET = os.getenv("TELEGRAM_WEBHOOK_SECRET")


def process_update(update):

    if "callback_query" in update:
        callback = update["callback_query"]
        message = callback.get("message", {})
        value = callback.get("data", "")
        text = value if value.startswith(("/yes:", "/no:")) else callback_text(value)
        answer_callback(callback["id"])
    else:
        message = update.get("message", {})
        text = message.get("text", "").strip()

    chat = message.get("chat", {})

    if chat.get("type") != "private":
        return

    chat_id = chat.get("id")

    if not chat_id or not text:
        return

    conversation = get_conversation(
        "telegram",
        str(chat_id)
    )

    cid = conversation["id"]

    result=route(conversation,text)
    if result.get("reply"):
        key=result.get("action_id")
        keyboard=[[{"text":"تأكيد","callback_data":"/yes:"+key},
                   {"text":"رفض","callback_data":"/no:"+key}]] if key else None
        send_telegram(chat_id,result["reply"],welcome_keyboard() if result.get("welcome") else keyboard)


@router.post("/telegram/webhook")
async def telegram_webhook(request: Request):

    received_secret = request.headers.get(
        "X-Telegram-Bot-Api-Secret-Token", ""
    )

    if not SECRET or not secrets.compare_digest(
        received_secret.encode(),
        SECRET.encode()
    ):
        raise HTTPException(
            status_code=403,
            detail="Invalid webhook secret"
        )

    update = await request.json()

    if not isinstance(update, dict):
        raise HTTPException(400, "Invalid update")

    await run_in_threadpool(process_update, update)

    return {"ok": True}

setup()
