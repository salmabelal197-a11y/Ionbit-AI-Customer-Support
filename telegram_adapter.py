import os
import httpx
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")


def send_telegram(chat_id, text, keyboard=None):

    if not TOKEN:
        raise RuntimeError("Telegram token missing")

    text = str(text)

    for start in range(0, len(text), 3500):

        payload = {
            "chat_id": chat_id,
            "text": text[start:start + 3500]
        }

        if keyboard and start + 3500 >= len(text):
            payload["reply_markup"] = {
                "inline_keyboard": keyboard
            }

        response = httpx.post(
            f"https://api.telegram.org/bot{TOKEN}/sendMessage",
            json=payload,
            timeout=30
        )

        if not response.is_success:
            raise RuntimeError("Telegram delivery failed")


def welcome_keyboard():

    return [
        [
            {"text": "الخدمات", "callback_data": "services"},
            {"text": "الأسعار", "callback_data": "prices"}
        ],
        [
            {"text": "حجز موعد", "callback_data": "booking"},
            {"text": "تحدث مع موظف", "callback_data": "human"}
        ]
    ]


def callback_text(value):

    return {
        "services": "شو خدماتكم؟",
        "prices": "شو أسعاركم؟",
        "booking": "بدي أحجز موعد",
        "human": "بدي أحكي مع موظف"
    }.get(value, "")


def answer_callback(callback_id):

    response = httpx.post(
        f"https://api.telegram.org/bot{TOKEN}/answerCallbackQuery",
        json={"callback_query_id": callback_id},
        timeout=15
    )

    if not response.is_success:
        raise RuntimeError("Callback acknowledgement failed")
