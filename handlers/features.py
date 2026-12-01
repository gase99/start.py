"""Bot commands. Fail closed on bad input; never present mock output as live."""

import logging
import math

from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from services import ai_engine, market_data

router = Router(name="features")
logger = logging.getLogger(__name__)
MOCK = "⚠️ SIMULATED DATA — educational only, not financial advice.\n"


def ticker_argument(command: CommandObject) -> str:
    args = (command.args or "").split()
    if len(args) != 1:
        raise ValueError("Provide exactly one ticker, for example: /analyze AAPL")
    return market_data.normalize_ticker(args[0])


def screener_arguments(args: str | None) -> tuple[float, int]:
    values = (args or "").split()
    if not values:
        return 30.0, 1_000_000
    if len(values) != 2:
        raise ValueError("Use /screener [max_pe min_volume], e.g. /screener 30 10000000")
    try:
        max_pe, min_volume = float(values[0]), int(values[1])
    except ValueError as exc:
        raise ValueError("P/E must be a number and volume a whole number.") from exc
    if not math.isfinite(max_pe) or not 0 < max_pe <= 10000 or not 0 <= min_volume <= 10**12:
        raise ValueError("P/E must be > 0 and ≤ 10000; volume must be between 0 and 1000000000000.")
    return max_pe, min_volume


@router.message(Command("screener"))
async def screener(message: Message, command: CommandObject) -> None:
    try:
        max_pe, min_volume = screener_arguments(command.args)
        results = await ai_engine.screen_stocks(max_pe, min_volume)
        lines = [f"{s['ticker']}: P/E {s['pe']:.1f}, volume {s['volume']:,}, mock score {s['score']}" for s in results]
        await message.answer(MOCK + f"Max P/E {max_pe:g}, min volume {min_volume:,}:\n" + ("\n".join(lines) or "No matches."))
    except ValueError as exc:
        await message.answer(str(exc))
    except Exception:
        logger.exception("Screener failed")
        await message.answer("Screener temporarily unavailable. Please try again later.")


@router.message(Command("picker"))
async def picker(message: Message) -> None:
    try:
        picks = await ai_engine.pick_stocks()
        lines = [f"{i}. {s['ticker']} — mock score {s['score']}/100" for i, s in enumerate(picks, 1)]
        await message.answer(MOCK + "Top 3 mock-ranked picks (static example, not a daily live ranking):\n" + "\n".join(lines))
    except Exception:
        logger.exception("Picker failed")
        await message.answer("Picker temporarily unavailable. Please try again later.")


@router.message(Command("advisor"))
async def advisor(message: Message, command: CommandObject) -> None:
    args = (command.args or "").split(maxsplit=1)
    if len(args) != 2 or args[0].lower() not in {"low", "medium", "high"} or not args[1].strip():
        await message.answer("Use /advisor <low|medium|high> <question>. Do not share sensitive financial information.")
        return
    try:
        response = await ai_engine.advisor(args[0].lower(), args[1])
        await message.answer(MOCK + "Mock advisor (generic guidance, no LLM connected):\n" + response)
    except Exception:
        logger.exception("Advisor failed")
        await message.answer("Advisor temporarily unavailable. Please try again later.")


@router.message(Command("analyze", "monitor", "volatility"))
async def ticker_features(message: Message, command: CommandObject) -> None:
    try:
        ticker = ticker_argument(command)
        data = await market_data.fetch_ohlcv(ticker)
        if command.command == "volatility":
            levels = ai_engine.volatility_levels(data)
            text = (f"{ticker} illustrative long setup (14-bar ATR {levels['atr']:.2f}):\n"
                    f"Entry: {levels['entry']:.2f} | Target: {levels['target']:.2f} | Stop: {levels['stop']:.2f}\n"
                    "Rules: entry = last close, target = entry + 2 ATR, stop = max(0, entry − ATR). "
                    "Stops and targets are not guaranteed to execute.")
        else:
            analysis = ai_engine.analyze_ohlcv(data)
            if command.command == "analyze":
                text = (f"{ticker}: close {analysis['close']:.2f}, RSI(14) {analysis['rsi']:.2f}, "
                        f"MACD {analysis['macd']:.2f}, signal {analysis['signal']:.2f}\n"
                        f"Prior 20-bar support {analysis['support']:.2f}, resistance {analysis['resistance']:.2f}; "
                        f"breakout: {analysis['breakout']} (close compared to previous highs/lows).")
            else:
                text = (f"{ticker} mock snapshot: {analysis['close']:.2f}; prior support {analysis['support']:.2f}, "
                        f"resistance {analysis['resistance']:.2f}.\n"
                        "No monitoring or alerts have been started. A real deployment needs a licensed live feed, "
                        "persistent subscriptions, and a managed WebSocket/background worker to detect crossings and send alerts.")
        await message.answer(MOCK + text)
    except ValueError as exc:
        await message.answer(str(exc))
    except Exception:
        logger.exception("Ticker feature failed")
        await message.answer("Analysis temporarily unavailable. Please try again later.")
