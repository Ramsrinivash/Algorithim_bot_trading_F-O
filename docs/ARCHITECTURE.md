# Architecture & Database Overview

- **Backend:** FastAPI (`backend/app/main.py`) with modular services (`broker/`, `data/`, `strategy/`, `risk/`, `orders/`, `services/`, `api/`).
- **Database:** PostgreSQL 16 (`17` normalized tables in `backend/app/db/schema.py`, managed via Alembic `0001_initial_schema.py`).
- **Cache/PubSub:** Redis 7 (`redis://localhost:6379/0`).
- **Frontend:** React + TypeScript + Vite + Tailwind CSS + TradingView `lightweight-charts`.
- **Timezone & Precision:** `Asia/Kolkata` everywhere; `Decimal` for all financial calculations.
