"""Welcome and feature help."""

from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, Message

from keyboards import main_keyboard

router = Router(name="start")

HELP = (
    "Commands (all prices and analysis are simulated):\n"
    "/screener [max_pe] [min_volume] — e.g. /screener 30 10000000\n"
    "/picker — three mock-ranked picks\n"
    "/advisor <low|medium|high> <question> — e.g. /advisor low How can I diversify?\n"
    "/analyze <ticker> — RSI, MACD and breakout\n"
    "/monitor <ticker> — simulated snapshot, not an active alert\n"
    "/volatility <ticker> — illustrative ATR-based levels"
)
DISCLAIMER = (
    "Financial disclaimer: Educational use only; not investment advice. "
    "No profits are guaranteed. You can lose some or all of your capital. "
    "Consult a qualified financial professional before making decisions."
)


@router.message(CommandStart())
async def start(message: Message) -> None:
    await message.answer(
        "Welcome to Intellectia AI! Explore simulated trading signals and financial analysis.\n\n"
        f"All market data and AI responses are fictional; nothing is live.\n\n{DISCLAIMER}",
        reply_markup=main_keyboard(),
    )


@router.callback_query(F.data == "help")
async def help_callback(callback: CallbackQuery) -> None:
    await callback.answer()
    if callback.message:
        await callback.message.answer(HELP)
