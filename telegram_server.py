from fastapi import FastAPI
from telegram_webhook import router
from database import init_db
from memory import init_memory

init_db()
init_memory()

app = FastAPI(
    docs_url=None,
    redoc_url=None,
    openapi_url=None
)

app.include_router(router)
