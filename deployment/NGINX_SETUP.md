# Nginx HTTPS & WebSocket Reverse Proxy Setup

## Requirements
- Terminate TLS (Let's Encrypt / Certbot) on `443` and redirect `80 -> 443`.
- Proxy `/api/` and `/ws/` to `backend:8000` with `Upgrade` and `Connection "upgrade"` headers.
- Set `X-Frame-Options DENY`, `X-Content-Type-Options nosniff`, `Strict-Transport-Security`.
- Never expose PostgreSQL (`5432`) or Redis (`6379`) to the public internet.
