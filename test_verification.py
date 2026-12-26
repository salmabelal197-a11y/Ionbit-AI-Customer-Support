import tempfile
from pathlib import Path
import database

with tempfile.TemporaryDirectory() as folder:

    database.DB_NAME = Path(folder) / "test.db"

    from memory import init_memory
    from pending_service import init_pending
    from customer_sessions import (
        init_customer_sessions,
        get_verified_customer
    )
    from verification_service import (
        init_verification,
        issue_demo_code,
        verify_code
    )

    database.init_db()
    init_memory()
    init_pending()
    init_customer_sessions()
    init_verification()

    conn = database.connect()

    with conn:
        conn.execute("""
            INSERT INTO conversations
            (id, channel, external_id)
            VALUES ('verify-test', 'web', 'test-user')
        """)

    conn.close()

    code = issue_demo_code("verify-test", 1)

    assert not verify_code("verify-test", "000000")
    print("Wrong code rejected: PASSED")

    assert verify_code("verify-test", code)
    print("Correct code accepted: PASSED")

    assert not verify_code("verify-test", code)
    print("Code reuse prevented: PASSED")

    assert get_verified_customer("verify-test") == 1
    print("Customer session created: PASSED")

    print("All verification tests passed!")
