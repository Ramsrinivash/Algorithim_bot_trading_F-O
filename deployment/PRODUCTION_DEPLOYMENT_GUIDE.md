# Production Deployment Guide (PAPER Mode Default)

1. Complete `CLOUD_SERVER_SETUP.md` and verify `PUBLIC_STATIC_IP`.
2. Copy `.env.production.example` to `.env.production` and populate secrets (never commit `.env.production`).
3. Keep `TRADING_MODE=PAPER` and `LIVE_TRADING_ENABLED=false`.
4. Run `docker compose -f docker-compose.production.yml up -d --build`.
5. Run Alembic migrations: `docker compose -f docker-compose.production.yml exec backend alembic upgrade head`.
6. Verify `/health` and `/api/v1/admin/overview`.
7. Verify Angel One connection in `Angel One Connection` (read-only).
8. Verify backups (`BACKUP_RESTORE.md`).
9. **Future LIVE Activation**: Requires SEBI/NSE/BSE/Angel One approvals, verified static IP, and explicit Phase 10/16 authorization.
