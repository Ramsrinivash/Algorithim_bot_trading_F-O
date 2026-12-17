from fastapi.testclient import TestClient
from app.main import app


def test_reports_require_auth():
    client = TestClient(app)
    assert client.get("/api/v1/reports/analytics").status_code == 401
    assert client.get("/api/v1/reports/export.csv").status_code == 401
