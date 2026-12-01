"""Deterministic, synthetic market data. No live feeds or external calls."""

import hashlib
import re

import numpy as np
import pandas as pd

TICKER_PATTERN = re.compile(r"^[A-Z][A-Z0-9.-]{0,9}$")

# Values are invented for demonstration, not real market snapshots.
STOCKS = [
    {"ticker": "AAPL", "pe": 26.5, "volume": 52_000_000, "score": 91},
    {"ticker": "MSFT", "pe": 32.1, "volume": 24_000_000, "score": 89},
    {"ticker": "NVDA", "pe": 38.4, "volume": 43_000_000, "score": 86},
    {"ticker": "SPY", "pe": 22.2, "volume": 61_000_000, "score": 82},
    {"ticker": "AMD", "pe": 19.7, "volume": 36_000_000, "score": 79},
]


def normalize_ticker(value: str) -> str:
    ticker = value.strip().upper()
    if not TICKER_PATTERN.fullmatch(ticker):
        raise ValueError("Ticker must be 1–10 letters/numbers, dots or hyphens, starting with a letter.")
    return ticker


async def fetch_stocks() -> list[dict]:
    """Replace with an async httpx call to a licensed provider when available."""
    return [stock.copy() for stock in STOCKS]


async def fetch_ohlcv(ticker: str, periods: int = 100) -> pd.DataFrame:
    """Generate a reproducible daily OHLCV series with valid high/low bounds."""
    ticker = normalize_ticker(ticker)
    if not 30 <= periods <= 500:
        raise ValueError("periods must be between 30 and 500")
    seed = int.from_bytes(hashlib.sha256(ticker.encode()).digest()[:8], "big")
    rng = np.random.default_rng(seed)
    close = (40 + seed % 200) * np.exp(np.cumsum(rng.normal(0.0005, 0.014, periods)))
    opening = close * (1 + rng.normal(0, 0.004, periods))
    high = np.maximum(opening, close) * (1 + rng.uniform(0.002, 0.018, periods))
    low = np.minimum(opening, close) * (1 - rng.uniform(0.002, 0.018, periods))
    return pd.DataFrame({
        "open": opening, "high": high, "low": low, "close": close,
        "volume": rng.integers(100_000, 10_000_000, periods),
    })
