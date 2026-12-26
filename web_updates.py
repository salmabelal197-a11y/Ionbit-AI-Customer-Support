from fastapi import APIRouter, Header, HTTPException
from database import connect
from uuid import UUID

router = APIRouter()


@router.get("/api/web/updates")
def web_updates(
    after: int = 0,
    x_session_id: str = Header(...)
):

    try:
        session = UUID(x_session_id)

        if session.version != 4 or str(session) != x_session_id:
            raise ValueError()

    except ValueError:
        raise HTTPException(400, "Invalid session")

    conn = connect()

    try:
        conversation = conn.execute("""
            SELECT id, status
            FROM conversations
            WHERE channel = 'web'
            AND external_id = ?
        """, (x_session_id,)).fetchone()

        if not conversation:
            return {
                "status": "bot",
                "messages": []
            }

        messages = conn.execute("""
            SELECT id, role, content, created_at
            FROM messages
            WHERE conversation_id = ?
            AND role = 'staff'
            AND id > ?
            ORDER BY id ASC
            LIMIT 100
        """, (
            conversation["id"],
            max(after, 0)
        )).fetchall()

        return {
            "status": conversation["status"],
            "messages": [dict(m) for m in messages]
        }

    finally:
        conn.close()
