from fastapi import APIRouter, Depends, HTTPException
from staff_auth import verify_staff
from conversation_service import (
    get_conversations,
    get_history
)
from handoff_service import (
    accept_handoff,
    return_to_bot
)
from database import connect

router = APIRouter(prefix="/api/staff")


def find_conversation(cid):
    conn = connect()

    try:
        row = conn.execute(
            "SELECT * FROM conversations WHERE id = ?",
            (cid,)
        ).fetchone()

        if not row:
            raise HTTPException(404, "Conversation not found")

        return dict(row)

    finally:
        conn.close()


@router.get("/stats")
def stats(staff=Depends(verify_staff)):

    conversations = get_conversations()

    return {
        "total": len(conversations),
        "waiting": sum(
            c["status"] == "waiting_human"
            for c in conversations
        ),
        "active": sum(
            c["status"] == "human"
            for c in conversations
        ),
        "bot": sum(
            c["status"] == "bot"
            for c in conversations
        )
    }


@router.get("/conversations")
def conversations(staff=Depends(verify_staff)):
    return get_conversations()


@router.get("/conversations/{cid}")
def conversation_details(cid: str, staff=Depends(verify_staff)):

    return {
        "conversation": find_conversation(cid),
        "messages": get_history(cid, limit=-1)
    }


@router.post("/conversations/{cid}/accept")
def accept(cid: str, staff=Depends(verify_staff)):

    if not accept_handoff(cid, staff):
        raise HTTPException(
            409,
            "Conversation is not waiting"
        )

    return {
        "success": True,
        "status": "human",
        "staff": staff
    }


@router.post("/conversations/{cid}/return")
def release(cid: str, staff=Depends(verify_staff)):

    conversation = find_conversation(cid)

    if conversation["assigned_to"] != staff:
        raise HTTPException(403, "Not assigned to you")

    if not return_to_bot(cid):
        raise HTTPException(409, "Cannot return conversation")

    return {
        "success": True,
        "status": "bot"
    }

from pydantic import BaseModel, Field
from telegram_adapter import send_telegram
from conversation_service import save_message


class StaffReply(BaseModel):
    text: str = Field(min_length=1, max_length=3000)


@router.post("/conversations/{cid}/reply")
def staff_reply(
    cid: str,
    body: StaffReply,
    staff=Depends(verify_staff)
):

    conversation = find_conversation(cid)

    if conversation["status"] != "human":
        raise HTTPException(
            409,
            "Take over the conversation first"
        )

    if conversation["assigned_to"] != staff:
        raise HTTPException(
            403,
            "Not assigned to you"
        )

    text = body.text.strip()

    if not text:
        raise HTTPException(400, "Empty message")

    if conversation["channel"] == "telegram":

        try:
            send_telegram(
                conversation["external_id"],
                "فريق الدعم | Ionbit\n\n" + text
            )

        except Exception:
            raise HTTPException(
                502,
                "Telegram delivery failed"
            )

    save_message(cid, "staff", text)

    return {
        "success": True,
        "message": "Reply saved",
        "channel": conversation["channel"]
    }
