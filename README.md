# Ionbit AI Assistant
Task 4 · Multi-channel deployment and human handoff

The website and Telegram use the same Python agent. A staff member can take ownership, reply on the original channel and return the conversation to the assistant.

## Architecture

```mermaid
flowchart TD
 W[Website widget] -->|POST /api/chat| B[FastAPI 8000]
 T[Telegram] -->|HTTPS webhook| C[Cloudflare Tunnel]
 C --> H[Telegram adapter 8001]
 B --> F[Rate limit and conversation routing]
 H --> F
 F --> A[Gemini agent and tools]
 A --> R[ChromaDB knowledge index]
 F --> D[(SQLite)]
 A --> D
 S[Staff dashboard] -->|Authenticated API| B
 B --> D
 B -->|Staff reply| T
 W -->|Poll staff replies| B
```

## Run on Windows
Use Python 3.11. Run commands from this directory. Package versions reflect the build environment. The first model download needs internet access.

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.venv\Scripts\python.exe -c "import secrets; from dotenv import set_key; set_key('.env','TELEGRAM_WEBHOOK_SECRET',secrets.token_urlsafe(32))"
notepad .env
```

Only copy the template on first setup. Fill in your Gemini key, BotFather token, staff username and a strong unique password. Keep the generated secret. Check availability of the model specified in agent.py for your account. Never commit .env.

```powershell
.venv\Scripts\python.exe database.py
.venv\Scripts\python.exe vector_store.py
.venv\Scripts\python.exe -m uvicorn backend:app --host 127.0.0.1 --port 8000
```

Open [website](http://127.0.0.1:8000/website), [staff](http://127.0.0.1:8000/staff), [health](http://127.0.0.1:8000/health) or [API docs](http://127.0.0.1:8000/docs). Staff access uses HTTP Basic. Keep port 8000 local. For same-origin embedding use `<script defer src="/static/widget.js"></script>`. Separate origins need an explicit CORS policy.

## Telegram
Install cloudflared. Leave the web server running. In separate terminals run each command:

```powershell
.venv\Scripts\python.exe -m uvicorn telegram_server:app --host 127.0.0.1 --port 8001
cloudflared tunnel --protocol http2 --url http://127.0.0.1:8001
.venv\Scripts\python.exe register_webhook.py
```

Enter only the HTTPS base URL of your own live tunnel. Registration replaces the bot's previous webhook. Repeat after a URL change. Test /start then /human. The tunnel exposes the webhook server only. A quick tunnel is temporary.

## Demo workflow
- Use fictional data. Send /verify in the customer chat. In a private terminal run `.venv\Scripts\python.exe booking_flow.py`. Enter the ticket and seeded demo customer ID 1. Send /code followed by the six digits in the same chat. Codes expire after five minutes. This simulates identity verification and requires a local operator.
- Ask for availability and choose a slot. Confirm or reject within ten minutes. Check the appointment list before retrying a failed request.
- A transfer sets waiting_human. Select the conversation in /staff and use Take Over, Send Reply and Return to AI. The web widget polls for staff replies. Telegram uses webhooks.
- Staff API aliases: GET /api/conversations with optional status and channel filters, GET /api/conversations/{id}, POST /api/conversations/{id}/reply with JSON text, and POST /api/conversations/{id}/release. The dashboard also uses /api/staff routes.
- Conversation history and summaries live in company.db. Rebuild vector_db after changing knowledge documents. Neither store is shipped.

## Limits
This is a single-machine training demo. Browser sessions use local storage. Do not use shared browsers for private data. Use authenticated server sessions, real identity verification, HTTPS and durable webhook delivery controls before production. The rate limit is 20 messages per rolling minute per chat and also per verified customer. Anonymous users can start new sessions. See TESTING.md for acceptance checks.
