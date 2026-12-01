from __future__ import annotations

import hmac
import logging
import os
from contextlib import asynccontextmanager
from typing import AsyncIterator

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from telegram import Update

from bot_app import build_application
from config import BOT_TOKEN, PORT, PUBLIC_URL, WEBHOOK_PATH, WEBHOOK_SECRET_TOKEN
from database import Database

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("portfolio_bot")

if not BOT_TOKEN:
    raise RuntimeError(
        "BOT_TOKEN kiritilmagan. Render Environment yoki .env fayliga Telegram bot tokenini kiriting."
    )

# The database is initialized before the bot accepts any updates.
database = Database()
database.initialize()
application = build_application(database)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    if not PUBLIC_URL:
        raise RuntimeError(
            "Webhook uchun PUBLIC_URL aniqlanmadi. Render avtomatik RENDER_EXTERNAL_URL beradi; "
            "boshqa hostingda PUBLIC_URL ni https://... ko'rinishida kiriting."
        )

    await application.initialize()
    await application.start()
    webhook_url = f"{PUBLIC_URL.rstrip('/')}/{WEBHOOK_PATH}"
    await application.bot.set_webhook(
        url=webhook_url,
        secret_token=WEBHOOK_SECRET_TOKEN,
        allowed_updates=Update.ALL_TYPES,
        drop_pending_updates=False,
    )
    logger.info("Telegram webhook sozlandi: %s", PUBLIC_URL)
    try:
        yield
    finally:
        # Do not delete the webhook on shutdown: Render may restart the process,
        # and the next instance will update the same webhook URL during startup.
        await application.stop()
        await application.shutdown()


app = FastAPI(title="Portfolio Order Telegram Bot", version="1.0.0", lifespan=lifespan)


@app.get("/")
async def root() -> dict[str, str]:
    return {"service": "portfolio-order-telegram-bot", "status": "ok"}


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "healthy"}


@app.post(f"/{WEBHOOK_PATH}")
async def telegram_webhook(request: Request) -> JSONResponse:
    received_secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
    if not hmac.compare_digest(received_secret, WEBHOOK_SECRET_TOKEN):
        raise HTTPException(status_code=403, detail="Invalid webhook secret")

    try:
        payload = await request.json()
        update = Update.de_json(payload, application.bot)
    except Exception as exc:  # malformed payloads should not crash the web service
        logger.warning("Webhook payload noto'g'ri: %s", exc)
        raise HTTPException(status_code=400, detail="Invalid Telegram update") from exc

    # PTB's update processor consumes this queue in the background and handles
    # each update without making Telegram wait for long-running bot handlers.
    await application.update_queue.put(update)
    return JSONResponse({"ok": True})


def run_local_polling() -> None:
    """Convenience mode for local testing; Render uses the webhook server."""
    logger.info("PUBLIC_URL topilmadi: lokal polling rejimi ishga tushmoqda.")
    application.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=False)


if __name__ == "__main__":
    if PUBLIC_URL:
        uvicorn.run(app, host="0.0.0.0", port=PORT, log_level="info")
    else:
        run_local_polling()
