import uuid
import json
from database import connect


def get_conversation(channel, external_id):
    with connect() as conn:
        conn.execute("""
            INSERT OR IGNORE INTO conversations
            (id, channel, external_id, status)
            VALUES (?, ?, ?, 'bot')
        """, (str(uuid.uuid4()), channel, external_id))

        row = conn.execute("""
            SELECT * FROM conversations
            WHERE channel = ? AND external_id = ?
        """, (channel, external_id)).fetchone()

        return dict(row)


def save_message(conversation_id, role, content, sources=None):
    with connect() as conn:
        conn.execute("""
            INSERT INTO messages
            (conversation_id, role, content, sources)
            VALUES (?, ?, ?, ?)
        """, (
            conversation_id,
            role,
            content,
            json.dumps(sources or [], ensure_ascii=False)
        ))

        conn.execute("""
            UPDATE conversations
            SET updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (conversation_id,))


def get_history(conversation_id, limit=15):
    with connect() as conn:
        rows = conn.execute("""
            SELECT * FROM messages
            WHERE conversation_id = ?
            ORDER BY id DESC
            LIMIT ?
        """, (conversation_id, limit)).fetchall()

        result = []

        for row in reversed(rows):
            item = dict(row)
            item["sources"] = json.loads(item["sources"] or "[]")
            result.append(item)

        return result


def get_conversations():
    with connect() as conn:
        rows = conn.execute("""
            SELECT * FROM conversations
            ORDER BY updated_at DESC
        """).fetchall()

        return [dict(row) for row in rows]


def set_status(conversation_id, status, summary=""):
    with connect() as conn:
        conn.execute("""
            UPDATE conversations
            SET status = ?, summary = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (status, summary, conversation_id))
