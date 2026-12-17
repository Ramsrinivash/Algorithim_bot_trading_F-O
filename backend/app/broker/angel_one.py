import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import pyotp
from SmartApi import SmartConnect
from app.core.config import Settings
from app.core.logging import get_logger

IST = ZoneInfo("Asia/Kolkata")
logger = get_logger(__name__)


class BrokerConfigError(ValueError):
    """Raised when required SmartAPI credentials are missing."""


class BrokerAuthError(RuntimeError):
    """Raised when SmartAPI authentication fails."""


class AngelOneBroker:
    """Manages Angel One SmartAPI session lifecycle (login, expiry check, logout)."""

    def __init__(
        self,
        settings: Settings,
        client_factory=SmartConnect,
        max_retries: int = 3,
        backoff_seconds: float = 0.5,
    ) -> None:
        self.settings = settings
        self._client_factory = client_factory
        self.max_retries = max_retries
        self.backoff_seconds = backoff_seconds
        self.client: SmartConnect | None = None
        self.jwt_token: str | None = None
        self.refresh_token: str | None = None
        self.feed_token: str | None = None
        self.session_expires_at: datetime | None = None

    def _validate_config(self) -> None:
        missing = [
            name
            for name, val in [
                ("SMARTAPI_API_KEY", self.settings.SMARTAPI_API_KEY),
                ("SMARTAPI_CLIENT_ID", self.settings.SMARTAPI_CLIENT_ID),
                ("SMARTAPI_PIN", self.settings.SMARTAPI_PIN),
                ("SMARTAPI_TOTP_SECRET", self.settings.SMARTAPI_TOTP_SECRET),
            ]
            if not val
        ]
        if missing:
            raise BrokerConfigError(f"Missing SmartAPI config: {', '.join(missing)}")

    def is_session_valid(self) -> bool:
        if not self.jwt_token or not self.session_expires_at:
            return False
        return datetime.now(IST) < self.session_expires_at

    def login(self) -> dict:
        self._validate_config()
        last_error: Exception | None = None

        for attempt in range(1, self.max_retries + 1):
            try:
                totp = pyotp.TOTP(self.settings.SMARTAPI_TOTP_SECRET).now()
                self.client = self._client_factory(api_key=self.settings.SMARTAPI_API_KEY)
                resp = self.client.generateSession(
                    self.settings.SMARTAPI_CLIENT_ID,
                    self.settings.SMARTAPI_PIN,
                    totp,
                )
                if not resp or not resp.get("status"):
                    msg = resp.get("message", "Authentication failed") if isinstance(resp, dict) else "Authentication failed"
                    raise BrokerAuthError(msg)

                data = resp.get("data") or {}
                self.jwt_token = data.get("jwtToken")
                self.refresh_token = data.get("refreshToken")
                self.feed_token = self.client.getfeedToken()
                # SmartAPI tokens are valid for the trading day; track a conservative 12h expiry in IST
                self.session_expires_at = datetime.now(IST) + timedelta(hours=12)
                logger.info("SmartAPI login succeeded for client_id=%s", self.settings.SMARTAPI_CLIENT_ID)
                return {"authenticated": True, "expires_at": self.session_expires_at.isoformat()}
            except BrokerConfigError:
                raise
            except Exception as exc:
                last_error = exc
                logger.warning("SmartAPI login attempt %d/%d failed: %s", attempt, self.max_retries, exc)
                if attempt < self.max_retries:
                    time.sleep(self.backoff_seconds * (2 ** (attempt - 1)))

        raise BrokerAuthError(f"SmartAPI login failed after {self.max_retries} attempts: {last_error}")

    def ensure_session(self) -> None:
        if not self.is_session_valid():
            logger.info("SmartAPI session missing or expired; re-authenticating.")
            self.login()

    def logout(self) -> bool:
        if not self.client or not self.settings.SMARTAPI_CLIENT_ID:
            self.jwt_token = None
            self.session_expires_at = None
            return True
        try:
            self.client.terminateSession(self.settings.SMARTAPI_CLIENT_ID)
        finally:
            self.jwt_token = None
            self.refresh_token = None
            self.feed_token = None
            self.session_expires_at = None
            logger.info("SmartAPI session terminated.")
        return True
