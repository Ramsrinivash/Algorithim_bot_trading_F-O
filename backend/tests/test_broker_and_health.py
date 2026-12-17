from datetime import datetime, timedelta
from unittest.mock import MagicMock
from zoneinfo import ZoneInfo
import pytest
from fastapi.testclient import TestClient

from app.broker.angel_one import AngelOneBroker, BrokerAuthError, BrokerConfigError
from app.core.config import Settings
from app.main import app

IST = ZoneInfo("Asia/Kolkata")


def _valid_settings() -> Settings:
    return Settings(
        SMARTAPI_API_KEY="test_api_key",
        SMARTAPI_CLIENT_ID="TEST123",
        SMARTAPI_PIN="1234",
        SMARTAPI_TOTP_SECRET="JBSWY3DPEHPK3PXP",
        MODE="paper",
    )


def test_login_success():
    mock_client = MagicMock()
    mock_client.generateSession.return_value = {
        "status": True,
        "data": {"jwtToken": "jwt_123", "refreshToken": "ref_123"},
    }
    mock_client.getfeedToken.return_value = "feed_123"

    broker = AngelOneBroker(
        settings=_valid_settings(),
        client_factory=lambda api_key: mock_client,
        max_retries=2,
        backoff_seconds=0.0,
    )
    result = broker.login()
    assert result["authenticated"] is True
    assert broker.is_session_valid() is True
    assert broker.logout() is True
    assert broker.is_session_valid() is False


def test_login_wrong_totp_fails_after_retries():
    mock_client = MagicMock()
    mock_client.generateSession.return_value = {
        "status": False,
        "message": "Invalid TOTP",
    }

    broker = AngelOneBroker(
        settings=_valid_settings(),
        client_factory=lambda api_key: mock_client,
        max_retries=2,
        backoff_seconds=0.0,
    )
    with pytest.raises(BrokerAuthError, match="Invalid TOTP"):
        broker.login()
    assert mock_client.generateSession.call_count == 2


def test_expired_session_triggers_relogin():
    mock_client = MagicMock()
    mock_client.generateSession.return_value = {
        "status": True,
        "data": {"jwtToken": "new_jwt", "refreshToken": "new_ref"},
    }
    mock_client.getfeedToken.return_value = "new_feed"

    broker = AngelOneBroker(
        settings=_valid_settings(),
        client_factory=lambda api_key: mock_client,
        max_retries=1,
        backoff_seconds=0.0,
    )
    broker.jwt_token = "old_jwt"
    broker.session_expires_at = datetime.now(IST) - timedelta(minutes=5)
    assert broker.is_session_valid() is False

    broker.ensure_session()
    assert broker.is_session_valid() is True
    assert broker.jwt_token == "new_jwt"


def test_missing_config_raises_error():
    bad_settings = Settings(
        SMARTAPI_API_KEY="",
        SMARTAPI_CLIENT_ID="",
        SMARTAPI_PIN="",
        SMARTAPI_TOTP_SECRET="",
    )
    broker = AngelOneBroker(settings=bad_settings)
    with pytest.raises(BrokerConfigError, match="Missing SmartAPI config"):
        broker.login()


def test_health_endpoint_no_secrets(monkeypatch):
    monkeypatch.setattr("app.api.health.check_database_health", lambda: True)
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["mode"] == "paper"
    assert body["timezone"] == "Asia/Kolkata"
    assert body["database"]["connected"] is True
    assert "SMARTAPI_API_KEY" not in str(body)
    assert "jwtToken" not in str(body)
