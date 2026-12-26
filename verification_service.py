import secrets
from database import connect


def init_verification():

    conn = connect()

    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS verification_codes (
                conversation_id TEXT PRIMARY KEY,
                customer_id INTEGER NOT NULL,
                code TEXT NOT NULL,
                attempts INTEGER DEFAULT 0,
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


def issue_demo_code(conversation_id, customer_id):

    code = str(secrets.randbelow(900000) + 100000)

    conn = connect()

    try:
        with conn:

            conn.execute("""
                INSERT INTO verification_codes
                (conversation_id, customer_id, code, expires_at)
                VALUES (?, ?, ?, datetime('now', '+5 minutes'))

                ON CONFLICT(conversation_id)
                DO UPDATE SET
                    customer_id = excluded.customer_id,
                    code = excluded.code,
                    attempts = 0,
                    expires_at = excluded.expires_at
            """, (conversation_id, customer_id, code))

        return code

    finally:
        conn.close()


def verify_code(conversation_id, supplied_code):

    conn = connect()

    try:
        conn.execute("BEGIN IMMEDIATE")

        row = conn.execute("""
            SELECT customer_id, code, attempts
            FROM verification_codes
            WHERE conversation_id = ?
            AND expires_at > CURRENT_TIMESTAMP
            AND attempts < 5
        """, (conversation_id,)).fetchone()

        if not row:
            conn.rollback()
            return False

        if not secrets.compare_digest(
            row["code"].encode(),
            str(supplied_code).strip().encode()
        ):

            conn.execute("""
                UPDATE verification_codes
                SET attempts = attempts + 1
                WHERE conversation_id = ?
            """, (conversation_id,))

            conn.commit()
            return False

        conn.execute("""
            DELETE FROM verification_codes
            WHERE conversation_id = ?
        """, (conversation_id,))

        conn.execute("""
            DELETE FROM pending_actions
            WHERE conversation_id = ?
            AND customer_id != ?
        """, (conversation_id, row["customer_id"]))

        conn.execute("""
            INSERT INTO customer_sessions
            (conversation_id, customer_id, expires_at)
            VALUES (?, ?, datetime('now', '+30 minutes'))

            ON CONFLICT(conversation_id)
            DO UPDATE SET
                customer_id = excluded.customer_id,
                verified_at = CURRENT_TIMESTAMP,
                expires_at = excluded.expires_at
        """, (conversation_id, row["customer_id"]))

        conn.commit()

        return True

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    init_verification()
    print("Verification service initialized successfully.")
