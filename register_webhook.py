from urllib.parse import urlsplit
import httpx
from dotenv import dotenv_values

cfg=dotenv_values(".env")
host=input("Your own HTTPS tunnel base URL (no path): ").strip().rstrip("/")
p=urlsplit(host)
if p.scheme!="https" or not p.hostname or p.path or p.query or p.fragment or p.username:
    raise SystemExit("Use an HTTPS base URL only.")
url=host+"/telegram/webhook"
secret=cfg.get("TELEGRAM_WEBHOOK_SECRET")
token=cfg.get("TELEGRAM_BOT_TOKEN")
if not secret or not token:raise SystemExit("Missing Telegram settings")
try:
    r=httpx.post("https://api.telegram.org/bot"+token+"/setWebhook",
      json=dict(url=url,secret_token=secret,allowed_updates=["message","callback_query"]),timeout=30)
    print("Telegram status",r.status_code,"Success",r.json().get("ok"))
except Exception:
    raise SystemExit("Telegram request failed. Check network and credentials.")
