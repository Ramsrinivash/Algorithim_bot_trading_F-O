# F&O Algo Trader v1.0.0-paper — Release Notes

## Completed Features
- **Paper Trading Engine:** ₹50,000.00 initial capital (`Decimal` arithmetic), `MARKET`/`LIMIT`/`SL`/`SL-M`, partial fills, 5s cancel, bid/ask + slippage, brokerage/taxes.
- **Strategy & Risk:** 9:15–9:30 IST ORB + VWAP, Nifty/Sensex selector, daily loss limit (₹1,000), max open positions (3), max order value (₹10,000), emergency stop.
- **Market Data & Backtesting:** Angel One SmartAPI TOTP auth, daily Scrip Master, 5-min candles, WebSocket reconnect & `>5s` stale flag, chronological backtester & in/out-of-sample optimizer.
- **Frontend:** React + TypeScript + Tailwind + TradingView Lightweight Charts, 2FA login, 20-module sidebar, CSV export.
- **Infrastructure:** Docker Compose (PostgreSQL 16 + Redis 7), Alembic 17-table schema, `pg_dump` backup.

## Known Limitations
- Live trading is **disabled by default** (`LiveExecutionAdapter.live_enabled = False`).
- Live market data requires your Angel One SmartAPI credentials in `backend/.env`.
