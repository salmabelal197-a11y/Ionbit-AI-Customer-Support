import json
import uuid
from database import connect


def init_pending():

    conn = connect()

    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS pending_actions (
                conversation_id TEXT PRIMARY KEY,
                action_id TEXT UNIQUE NOT NULL,
                customer_id INTEGER NOT NULL,
                action TEXT NOT NULL,
                payload TEXT NOT NULL,
                summary TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP NOT NULL,
                FOREIGN KEY (conversation_id)
                    REFERENCES conversations(id),
                FOREIGN KEY (customer_id)
                    REFERENCES customers(id)
            )
        """)

        conn.commit()

    finally:
        conn.close()


def save_pending(conversation_id, pending):

    conn = connect()

    try:
        action_id = str(uuid.uuid4())

        args = pending["args"]

        with conn:

            conn.execute("""
                DELETE FROM pending_actions
                WHERE expires_at <= CURRENT_TIMESTAMP
            """)

            conn.execute("""
                INSERT INTO pending_actions (
                    conversation_id,
                    action_id,
                    customer_id,
                    action,
                    payload,
                    summary,
                    expires_at
                )
                VALUES (?, ?, ?, ?, ?, ?,
                datetime('now', '+10 minutes'))
            """, (
                conversation_id,
                action_id,
                args["customer_id"],
                pending["action"],
                json.dumps(args, ensure_ascii=False),
                pending["summary"]
            ))

        return action_id

    finally:
        conn.close()


def get_pending(conversation_id):

    conn = connect()

    try:
        row = conn.execute("""
            SELECT * FROM pending_actions
            WHERE conversation_id = ?
            AND expires_at > CURRENT_TIMESTAMP
        """, (conversation_id,)).fetchone()

        if not row:
            return None

        return {
            "action_id": row["action_id"],
            "customer_id": row["customer_id"],
            "action": row["action"],
            "args": json.loads(row["payload"]),
            "summary": row["summary"]
        }

    finally:
        conn.close()


def clear_pending(conversation_id):

    conn = connect()

    try:
        with conn:
            conn.execute("""
                DELETE FROM pending_actions
                WHERE conversation_id = ?
            """, (conversation_id,))

    finally:
        conn.close()


if __name__ == "__main__":
    init_pending()
    print("Pending actions table initialized successfully.")
