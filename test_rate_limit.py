import httpx
import uuid
import time

session = str(uuid.uuid4())

url = "http://127.0.0.1:8000/api/chat"

allowed = 0
limited = 0
errors = 0

start = time.monotonic()

with httpx.Client(timeout=15) as client:

    for i in range(1, 26):

        try:
            response = client.post(
                url,
                json={
                    "conversation_id": session,
                    "channel": "web",
                    "text": "/no:rate-limit-test"
                }
            )

            data = response.json()

            if data.get("limited"):
                limited += 1
                print(f"Message {i}: BLOCKED")

            elif response.status_code == 200 and data.get("reply"):
                allowed += 1
                print(f"Message {i}: ALLOWED")

            else:
                errors += 1
                print(f"Message {i}: ERROR")

        except httpx.HTTPError:
            errors += 1

elapsed = time.monotonic() - start

print("\n========== TEST RESULTS ==========")
print("Total messages: 25")
print("Allowed:", allowed)
print("Blocked:", limited)
print("Errors:", errors)
print("Time:", round(elapsed, 2), "seconds")

if allowed == 20 and limited == 5 and errors == 0 and elapsed < 60:
    print("RATE LIMIT TEST: PASSED")
else:
    print("RATE LIMIT TEST: FAILED")
