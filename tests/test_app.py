import unittest
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
from pydantic import ValidationError

from config import Settings
from handlers.features import screener_arguments, ticker_argument
from services import ai_engine, market_data
from main import app, lifespan


class ServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_mock_data_and_indicators(self):
        data = await market_data.fetch_ohlcv("aapl")
        self.assertEqual(len(data), 100)
        self.assertTrue((data.high >= data[["open", "close"]].max(axis=1)).all())
        self.assertTrue((data.low <= data[["open", "close"]].min(axis=1)).all())
        self.assertTrue(data.equals(await market_data.fetch_ohlcv("AAPL")))
        result = ai_engine.analyze_ohlcv(data)
        self.assertTrue(0 <= result["rsi"] <= 100)
        self.assertEqual(result["resistance"], data.high.iloc[-21:-1].max())
        levels = ai_engine.volatility_levels(data)
        self.assertLess(levels["stop"], levels["entry"])
        self.assertGreater(levels["target"], levels["entry"])

    async def test_screen_and_picker(self):
        results = await ai_engine.screen_stocks(30, 50_000_000)
        self.assertEqual({s["ticker"] for s in results}, {"AAPL", "SPY"})
        self.assertEqual(len(await ai_engine.pick_stocks()), 3)
        self.assertIn("generic", await ai_engine.advisor("low", "How?"))
        with self.assertRaises(ValueError):
            await ai_engine.advisor("invalid", "How?")

    def test_validation(self):
        self.assertEqual(screener_arguments(None), (30, 1_000_000))
        for bad in ("nan 3", "inf 3", "-1 2", "30 -1", "30", "blah 10"):
            with self.assertRaises(ValueError):
                screener_arguments(bad)
        for bad in ("", "AAPL MSFT", "<script>", "A" * 11):
            with self.assertRaises(ValueError):
                ticker_argument(MagicMock(args=bad))
        with self.assertRaises(ValidationError):
            Settings(bot_token="123:example", webhook_url="http://bad", webhook_secret="secret", _env_file=None)
        with self.assertRaises(ValidationError):
            Settings(bot_token="123:example", webhook_url="https://example.com/path", webhook_secret="secret", _env_file=None)


class WebhookTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # Inject stubs without contacting Telegram or starting the lifespan.
        app.state.settings = MagicMock(webhook_secret="correct-secret")
        app.state.bot = MagicMock()
        app.state.dispatcher = MagicMock(feed_update=AsyncMock())
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()

    async def test_webhook_auth_and_validation(self):
        response = await self.client.post("/telegram/webhook", json={"update_id": 123})
        self.assertEqual(response.status_code, 403)
        headers = {"X-Telegram-Bot-Api-Secret-Token": "correct-secret"}
        response = await self.client.post("/telegram/webhook", content="invalid", headers=headers)
        self.assertEqual(response.status_code, 400)
        response = await self.client.post("/telegram/webhook", json={"update_id": 123}, headers=headers)
        self.assertEqual(response.status_code, 200)
        app.state.dispatcher.feed_update.assert_awaited_once()
        response = await self.client.post("/telegram/webhook", content=b"x" * 1_000_001, headers=headers)
        self.assertEqual(response.status_code, 413)
        self.assertEqual((await self.client.get("/healthz")).json(), {"status": "ok"})

    async def test_processing_failure_is_retryable(self):
        app.state.dispatcher.feed_update.side_effect = RuntimeError("temporary")
        transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post("/telegram/webhook", json={"update_id": 1},
                                         headers={"X-Telegram-Bot-Api-Secret-Token": "correct-secret"})
        self.assertEqual(response.status_code, 500)


class LifecycleTests(unittest.IsolatedAsyncioTestCase):
    async def test_register_and_close(self):
        settings = Settings(bot_token="123:example", webhook_url="https://example.com",
                            webhook_secret="correct-secret", _env_file=None)
        bot = MagicMock()
        bot.set_webhook = AsyncMock(return_value=True)
        bot.session.close = AsyncMock()
        with patch("main.Settings", return_value=settings), patch("main.Bot", return_value=bot):
            async with lifespan(app):
                bot.set_webhook.assert_awaited_once()
                arguments = bot.set_webhook.call_args.kwargs
                self.assertEqual(arguments["url"], "https://example.com/telegram/webhook")
                self.assertEqual(arguments["secret_token"], "correct-secret")
                self.assertFalse(arguments["drop_pending_updates"])
            bot.session.close.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
