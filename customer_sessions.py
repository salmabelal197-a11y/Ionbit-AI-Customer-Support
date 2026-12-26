from database import connect


def init_customer_sessions():

    conn = connect()

    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS customer_sessions (
                conversation_id TEXT PRIMARY KEY,
                customer_id INTEGER NOT NULL,
                verified_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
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


def get_verified_customer(conversation_id):

    conn = connect()

    try:
        row = conn.execute("""
            SELECT customer_id
            FROM customer_sessions
            WHERE conversation_id = ?
            AND expires_at > CURRENT_TIMESTAMP
        """, (conversation_id,)).fetchone()

        if row:
            return row["customer_id"]

        return None

    finally:
        conn.close()


def bind_verified_customer(conversation_id, customer_id):
    """Internal use only after successful verification."""

    conn = connect()

    try:
        with conn:

            customer = conn.execute("""
                SELECT id FROM customers
                WHERE id = ?
            """, (customer_id,)).fetchone()

            if not customer:
                raise ValueError("Customer not found")

            conn.execute("""
                DELETE FROM pending_actions
                WHERE conversation_id = ?
                AND customer_id != ?
            """, (conversation_id, customer_id))

            conn.execute("""
                INSERT INTO customer_sessions
                (conversation_id, customer_id, expires_at)
                VALUES (?, ?, datetime('now', '+30 minutes'))

                ON CONFLICT(conversation_id)
                DO UPDATE SET
                    customer_id = excluded.customer_id,
                    verified_at = CURRENT_TIMESTAMP,
                    expires_at = excluded.expires_at
            """, (conversation_id, customer_id))

    finally:
        conn.close()


def clear_customer_session(conversation_id):

    conn = connect()

    try:
        with conn:
            conn.execute("""
                DELETE FROM customer_sessions
                WHERE conversation_id = ?
            """, (conversation_id,))

            conn.execute("""
                DELETE FROM pending_actions
                WHERE conversation_id = ?
            """, (conversation_id,))

    finally:
        conn.close()


if __name__ == "__main__":
    init_customer_sessions()
    print("Customer sessions initialized successfully.")
