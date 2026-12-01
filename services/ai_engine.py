"""Mock AI features and deterministic technical calculations, not financial advice."""

import pandas as pd
from ta.momentum import RSIIndicator
from ta.trend import MACD
from ta.volatility import AverageTrueRange

from services.market_data import fetch_stocks


async def screen_stocks(max_pe: float, min_volume: int) -> list[dict]:
    stocks = await fetch_stocks()
    return sorted(
        (s for s in stocks if s["pe"] <= max_pe and s["volume"] >= min_volume),
        key=lambda s: s["score"], reverse=True,
    )


async def pick_stocks() -> list[dict]:
    return sorted(await fetch_stocks(), key=lambda s: s["score"], reverse=True)[:3]


async def advisor(risk: str, question: str) -> str:
    """Stand-in for an LLM; it never calls OpenAI or analyzes user portfolios."""
    guidance = {
        "low": "Focus on capital preservation, diversification, and position sizing.",
        "medium": "Consider a diversified allocation and define your downside before trading.",
        "high": "Higher risk can mean larger losses; limit position size and avoid excessive leverage.",
    }
    if risk not in guidance or not question.strip():
        raise ValueError("Choose low, medium or high risk and provide a question.")
    return f"{guidance[risk]} This generic mock response does not assess your personal circumstances."


def analyze_ohlcv(data: pd.DataFrame) -> dict:
    """Use only previous 20 bars for breakout levels (no look-ahead)."""
    if len(data) < 35:
        raise ValueError("At least 35 bars are required for RSI and MACD.")
    close = data["close"].astype(float)
    macd = MACD(close)
    prior = data.iloc[-21:-1]
    resistance = float(prior["high"].max())
    support = float(prior["low"].min())
    last = float(close.iloc[-1])
    breakout = "above resistance" if last > resistance else "below support" if last < support else "none"
    return {
        "close": last, "rsi": float(RSIIndicator(close).rsi().iloc[-1]),
        "macd": float(macd.macd().iloc[-1]),
        "signal": float(macd.macd_signal().iloc[-1]),
        "support": support, "resistance": resistance, "breakout": breakout,
    }


def volatility_levels(data: pd.DataFrame) -> dict:
    """Illustrative long setup: entry=close, target=close+2 ATR, stop=close-ATR."""
    if len(data) < 15:
        raise ValueError("At least 15 bars are required for ATR.")
    atr = float(AverageTrueRange(data["high"], data["low"], data["close"], window=14).average_true_range().iloc[-1])
    entry = float(data["close"].iloc[-1])
    return {"atr": atr, "entry": entry, "target": entry + 2 * atr, "stop": max(0.0, entry - atr)}
