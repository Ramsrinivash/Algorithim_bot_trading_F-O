from fastapi.testclient import TestClient
from app.core.security import LoginRateLimiter, SessionManager, hash_password, verify_password
from app.main import app


def test_argon2id_password_hashing():
    hashed = hash_password("MyStrongPass!99")
    assert hashed.startswith("$argon2id$")
    assert verify_password("MyStrongPass!99", hashed) is True
    assert verify_password("wrong", hashed) is False


def test_redis_session_lifecycle_and_logout():
    sm = SessionManager(ttl_seconds=60)
    token = sm.create_session()
    assert sm.validate_session(token) is True

    sm.revoke_session(token)
    assert sm.validate_session(token) is False


def test_login_rate_limiter():
    rl = LoginRateLimiter(max_attempts=3, window_seconds=60)
    rl.reset("test-ip")
    assert rl.is_locked("test-ip") is False
    rl.record_failure("test-ip")
    rl.record_failure("test-ip")
    rl.record_failure("test-ip")
    assert rl.is_locked("test-ip") is True
    rl.reset("test-ip")


def test_api_unauthorized_without_token():
    client = TestClient(app)
    assert client.post("/api/auth/logout").status_code == 401
    assert client.post("/api/kill-switch").status_code == 401
