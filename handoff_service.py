from database import connect
from conversation_service import get_history


def wants_human(text):

    text = text.strip().lower()

    phrases = [
        "بدي أحكي مع موظف",
        "بدي احكي مع موظف",
        "بدي موظف",
        "تحدث مع موظف",
        "حولني لموظف",
        "بدي احكي مع انسان",
        "موظف",
        "human",
        "talk to a human",
        "talk to an agent",
        "human support",
        "speak to a person",
        "/human"
    ]

    return text in phrases


def create_handoff_summary(conversation_id):

    history = get_history(conversation_id, limit=8)

    messages = [
        item["content"][:250]
        for item in history
        if item["role"] == "user"
    ]

    if not messages:
        return "Customer requested human support."

    return "Recent customer messages:\n" + "\n".join(
        "- " + message for message in messages[-4:]
    )


def request_handoff(conversation_id):

    summary = create_handoff_summary(conversation_id)

    conn = connect()

    try:
        with conn:
            result = conn.execute("""
                UPDATE conversations
                SET status = 'waiting_human',
                    summary = ?,
                    assigned_to = NULL,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ? AND status = 'bot'
            """, (summary, conversation_id))

            return result.rowcount == 1

    finally:
        conn.close()


def accept_handoff(conversation_id, staff_name):

    conn = connect()

    try:
        with conn:
            result = conn.execute("""
                UPDATE conversations
                SET status = 'human',
                    assigned_to = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                AND status = 'waiting_human'
            """, (staff_name, conversation_id))

            return result.rowcount == 1

    finally:
        conn.close()


def return_to_bot(conversation_id):

    conn = connect()

    try:
        with conn:
            result = conn.execute("""
                UPDATE conversations
                SET status = 'bot',
                    assigned_to = NULL,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                AND status IN ('human', 'waiting_human')
            """, (conversation_id,))

            return result.rowcount == 1

    finally:
        conn.close()
