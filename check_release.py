import os
os.environ.update(GEMINI_API_KEY="offline-demo-only",TELEGRAM_WEBHOOK_SECRET="local-test",TELEGRAM_BOT_TOKEN="offline",STAFF_USERNAME="demo",STAFF_PASSWORD="offline-demo")
from fastapi.testclient import TestClient
from backend import app
from telegram_server import app as telegram
with TestClient(app) as client:
    for path in ["/health","/website","/static/widget.js"]:
        r=client.get(path)
        assert r.status_code==200,(path,r.status_code)
    for path in ["/staff","/api/conversations","/api/staff/stats"]:
        assert client.get(path).status_code in (401,403),path
    assert client.post("/api/chat",json={"channel":"telegram","conversation_id":"x","text":"test"}).status_code==422
    paths=client.get("/openapi.json").json()["paths"]
    for suffix in ["","/{id}","/{id}/reply","/{id}/release"]:
        assert "/api/conversations"+suffix in paths
with TestClient(telegram) as client:
    assert client.post("/telegram/webhook",json={}).status_code==403
    assert client.get("/staff").status_code==404
print("PASS: local routes, staff access controls, channel validation, webhook rejection")
