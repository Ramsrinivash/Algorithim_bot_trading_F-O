# PostgreSQL & Redis Backup and Restore Guide

## Daily & Manual Backup
```bash
docker compose -f docker-compose.production.yml exec -T postgres \
  pg_dump -U algo -Fc fo_algo > backups/fo_algo_$(date +%F_%H%M).dump
```
- Verify backup integrity with `pg_restore --list backups/<file>.dump`.
- Retain daily backups for 30 days on encrypted off-server storage.

## Restore Procedure
```bash
docker compose -f docker-compose.production.yml exec -T postgres \
  pg_restore -U algo -d fo_algo --clean --if-exists < backups/<file>.dump
```
- Never delete existing trading history without a verified backup.
- Redis is a session/cache layer only; PostgreSQL remains the authoritative financial ledger.
