from contextlib import closing
from fastapi import APIRouter, Depends
from database import connect
from staff_auth import verify_staff
from staff_api import staff_reply, release, conversation_details, StaffReply

router=APIRouter(prefix="/api/conversations")

@router.get("")
def inbox(status: str = "", channel: str = "", staff=Depends(verify_staff)):
    with closing(connect()) as db:
        rows=db.execute("""SELECT c.*, (SELECT content FROM messages m
        WHERE m.conversation_id=c.id ORDER BY m.id DESC LIMIT 1) AS last_message
        FROM conversations c WHERE (?='' OR c.status=?) AND (?='' OR c.channel=?)
        ORDER BY updated_at DESC""",(status,status,channel,channel))
        return [dict(r) for r in rows]

@router.get("/{id}")
def detail(id:str,staff=Depends(verify_staff)):
    return conversation_details(id,staff)

@router.post("/{id}/reply")
def reply(id:str,body:StaffReply,staff=Depends(verify_staff)):
    return staff_reply(id,body,staff)

@router.post("/{id}/release")
def back(id:str,staff=Depends(verify_staff)):
    return release(id,staff)
