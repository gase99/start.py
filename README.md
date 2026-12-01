# Intellectia AI

An asynchronous Telegram bot for **educational demonstrations**, served exclusively via FastAPI webhooks. All market data, scores, picks, and advisor responses are synthetic. No market data provider or LLM is connected, and no profits are guaranteed. This is not investment advice. Real trading can result in total loss. Consult an appropriately licensed professional.

## Requirements and local setup

Python 3.10+, a Telegram bot token from [@BotFather](https://t.me/BotFather), and a public HTTPS origin reachable by Telegram are required. An OpenAI key is **not** needed; `OPENAI_API_KEY` is reserved and unused. A real Telegram token and public HTTPS endpoint are needed even in mock mode: mocks only replace market/AI services, not Telegram.

```bash
python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
cp .env.example .env
python -c 'import secrets; print(secrets.token_urlsafe(32))'
```

Edit `.env`: set `BOT_TOKEN`, `WEBHOOK_URL` to your public **HTTPS origin** (e.g. `https://example.com`, no path or trailing webhook suffix), and set `WEBHOOK_SECRET` to the random string printed above. Never commit `.env`. Start:

```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

Use an HTTPS tunnel or deploy to an HTTPS host for local webhook testing; the external origin must route `/telegram/webhook` to this app. The app registers `WEBHOOK_URL/telegram/webhook` with Telegram at startup and verifies Telegram's `X-Telegram-Bot-Api-Secret-Token` header before parsing updates. Startup fails if configuration or webhook registration fails. `GET /healthz` is a health check. There is no polling. Only one webhook URL can be registered per bot; do not use the same bot token for separate environments. Webhooks are intentionally not deleted on shutdown, which avoids breaking rolling deployments.

## Bot commands

- `/start` — welcome, disclaimer, and an inline help button.
- `/screener [max_pe min_volume]` — mock filter; default 30 and 1,000,000, e.g. `/screener 30 10000000`.
- `/picker` — three static mock-ranked examples, not live daily recommendations.
- `/advisor <low|medium|high> <question>` — generic, risk-aware mock response. No LLM, context, or personal portfolio analysis; do not share sensitive information.
- `/analyze AAPL` — synthetic daily OHLCV, RSI(14), MACD and its signal; breakout compares last close to the previous 20 bars' highs/lows.
- `/monitor AAPL` — mock snapshot only. It does **not** subscribe, monitor in real time, or send alerts.
- `/volatility AAPL` — illustrative long entry = last close, target = entry + 2 × ATR(14), stop = max(0, entry − ATR). Fills and stops are not guaranteed.

Mock series are deterministic per ticker and contain no timestamps or real prices. Service functions are asynchronous where integration boundaries would normally involve network I/O; replace them with `httpx.AsyncClient` calls to licensed data/LLM providers, including timeouts, authentication, retries, validation and rate limiting. Never use synthetic values for trading. Consult legal/compliance experts before offering regulated advice.

To implement real monitoring, use a licensed live WebSocket feed or a separately managed worker/task with reconnect/backoff, persisted subscriptions and alert deduplication. A bare `asyncio.create_task` inside a webhook handler is not durable across restarts or multiple instances. No alert infrastructure is implemented here.

## Deploy to Render (example)

1. Push this repository to GitHub; create a Render Python web service pointing to it. Choose the intended production branch (e.g. `main`), and set the build command to `pip install -r requirements.txt`.
2. Set the start command to `uvicorn main:app --host 0.0.0.0 --port $PORT`. Set `BOT_TOKEN`, `WEBHOOK_URL` (your Render HTTPS origin) and `WEBHOOK_SECRET` as environment variables in Render; keep them secret. `OPENAI_API_KEY` is optional and currently unused. Disable independent auto-deploy if using the workflow hook to avoid duplicate deployments.
3. Deploy, check `/healthz` and application logs for webhook registration, then send `/start` to the bot. A valid token and reachable HTTPS endpoint are mandatory. Telegram retries failed deliveries, so production integrations should be idempotent and robust to duplicates.
4. Optional CI/CD: create a Render Deploy Hook. Set GitHub Actions repository secret `RENDER_DEPLOY_HOOK` to that URL and repository variable `ENABLE_RENDER_DEPLOY` to `true`. `.github/workflows/deploy.yml` runs tests on pushes to `main`; only after success does the optional job POST to the hook. This triggers a deployment, but does not wait for or verify its completion. No secrets are committed. Without the variable, deployment is skipped.

For a different cloud/VPS, replace the deploy step with the provider's secure deployment process. Lock transitive dependencies and pin action versions, add observability, external data validation, rate limiting, durable storage, idempotency and security/compliance reviews before using real money or production traffic. Current mocks and in-memory processing are a starting point, not a production-ready financial system.

## Tests

```bash
python -m unittest discover -s tests -v
```

Tests use mock data and stub the Telegram dispatcher; they do not need API keys, network access, or a running bot. Verify real webhook delivery separately with your own token and HTTPS deployment.
