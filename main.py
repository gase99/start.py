"""FastAPI webhook entry point. No polling is started by this application."""

import hmac
import json
import logging
from contextlib import asynccontextmanager

from aiogram import Bot, Dispatcher
from aiogram.types import Update
from fastapi import FastAPI, HTTPException, Request
from pydantic import ValidationError

from config import Settings
from handlers.features import router as features_router
from handlers.start import router as start_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
MAX_UPDATE_BYTES = 1_000_000


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = Settings()
    bot = Bot(token=settings.bot_token)
    dispatcher = Dispatcher()
    dispatcher.include_routers(start_router, features_router)
    app.state.settings = settings
    app.state.bot = bot
    app.state.dispatcher = dispatcher
    try:
        # Retain pending updates across deploys; fail startup if registration fails.
        registered = await bot.set_webhook(
            url=settings.telegram_webhook_url,
            secret_token=settings.webhook_secret,
            allowed_updates=dispatcher.resolve_used_update_types(),
            drop_pending_updates=False,
        )
        if not registered:
            raise RuntimeError("Telegram refused webhook registration")
        logger.info("Telegram webhook registered")
        yield
    finally:
        # Do not delete the webhook here: another instance may already be serving it.
        await bot.session.close()


app = FastAPI(title="Intellectia AI", lifespan=lifespan, docs_url=None, redoc_url=None)


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/telegram/webhook")
async def telegram_webhook(request: Request) -> dict[str, bool]:
    secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
    expected = request.app.state.settings.webhook_secret
    # Encode safely: compare_digest on str raises TypeError for non-ASCII input.
    if not hmac.compare_digest(secret.encode("utf-8"), expected.encode("utf-8")):
        raise HTTPException(status_code=403, detail="Forbidden")
    # Limit request size even when Content-Length is absent or misleading.
    body = bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body) > MAX_UPDATE_BYTES:
            raise HTTPException(status_code=413, detail="Update too large")
    try:
        payload = json.loads(body)
        update = Update.model_validate(payload, context={"bot": request.app.state.bot})
    except (ValueError, ValidationError):
        raise HTTPException(status_code=400, detail="Invalid update") from None
    # Await processing so Telegram can retry if an unhandled error occurs.
    await request.app.state.dispatcher.feed_update(request.app.state.bot, update)
    return {"ok": True}
