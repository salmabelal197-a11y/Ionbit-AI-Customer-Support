import tempfile
from pathlib import Path
import database

with tempfile.TemporaryDirectory() as folder:

    database.DB_NAME = Path(folder) / "test.db"

    from memory import init_memory
    from pending_service import init_pending
    from customer_sessions import (
        init_customer_sessions,
        bind_verified_customer,
        get_verified_customer,
        clear_customer_session
    )

    database.init_db()
    init_memory()
    init_pending()
    init_customer_sessions()

    conn = database.connect()

    with conn:
        conn.execute("""
            INSERT INTO conversations
            (id, channel, external_id)
            VALUES ('session-a', 'web', 'test-a')
        """)

        conn.execute("""
            INSERT INTO conversations
            (id, channel, external_id)
            VALUES ('session-b', 'telegram', 'test-b')
        """)

    conn.close()

    assert get_verified_customer("session-a") is None

    bind_verified_customer("session-a", 1)
    bind_verified_customer("session-b", 2)

    assert get_verified_customer("session-a") == 1
    assert get_verified_customer("session-b") == 2

    print("Customer isolation: PASSED")

    clear_customer_session("session-a")

    assert get_verified_customer("session-a") is None
    assert get_verified_customer("session-b") == 2

    print("Session removal: PASSED")
    print("Customer session tests completed.")
