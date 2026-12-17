import secrets
import time
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
import redis
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)
_ph = PasswordHasher()  # Argon2id by default


def hash_password(plain: str) -> str:
    return _ph.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    if not hashed:
        return False
    try:
        return _ph.verify(hashed, plain)
    except (VerifyMismatchError, Exception):
        return False


class SessionManager:
    """Redis-backed session manager with 12-hour TTL and safe fallback on Redis disconnect."""

    def __init__(self, redis_url: str | None = None, ttl_seconds: int = 12 * 3600) -> None:
        self.ttl_seconds = ttl_seconds
        self._client = redis.Redis.from_url(redis_url or settings.REDIS_URL, decode_responses=True, socket_connect_timeout=1)

    def create_session(self) -> str:
        token = secrets.token_urlsafe(32)
        try:
            self._client.setex(f"session:{token}", self.ttl_seconds, "active")
        except redis.RedisError as exc:
            logger.error("Redis unavailable during session creation: %s", exc)
            raise RuntimeError("Session store unavailable") from exc
        return token

    def validate_session(self, token: str) -> bool:
        if not token:
            return False
        try:
            return self._client.get(f"session:{token}") == "active"
        except redis.RedisError as exc:
            logger.error("Redis unavailable during session validation: %s", exc)
            return False

    def revoke_session(self, token: str) -> None:
        if not token:
            return
        try:
            self._client.delete(f"session:{token}")
        except redis.RedisError as exc:
            logger.error("Redis unavailable during session revocation: %s", exc)


class LoginRateLimiter:
    """Redis-backed progressive login rate limiter (5 failed attempts -> 60s lockout)."""

    def __init__(self, redis_url: str | None = None, max_attempts: int = 5, window_seconds: int = 60) -> None:
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._client = redis.Redis.from_url(redis_url or settings.REDIS_URL, decode_responses=True, socket_connect_timeout=1)
        self._fallback: dict[str, tuple[int, float]] = {}

    def is_locked(self, key: str) -> bool:
        try:
            val = self._client.get(f"ratelimit:{key}")
            return int(val) >= self.max_attempts if val else False
        except redis.RedisError:
            cnt, exp = self._fallback.get(key, (0, 0.0))
            return cnt >= self.max_attempts and time.time() < exp

    def record_failure(self, key: str) -> None:
        try:
            rkey = f"ratelimit:{key}"
            cnt = self._client.incr(rkey)
            if cnt == 1:
                self._client.expire(rkey, self.window_seconds)
        except redis.RedisError:
            cnt, exp = self._fallback.get(key, (0, time.time() + self.window_seconds))
            if time.time() >= exp:
                cnt = 0
                exp = time.time() + self.window_seconds
            self._fallback[key] = (cnt + 1, exp)

    def reset(self, key: str) -> None:
        try:
            self._client.delete(f"ratelimit:{key}")
        except redis.RedisError:
            self._fallback.pop(key, None)
