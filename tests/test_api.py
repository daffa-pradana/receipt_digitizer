"""API-layer tests that don't need a live Postgres or EasyOCR/torch.

easyocr (PyTorch) is stubbed out before importing app.api, purely so this
file can import the FastAPI app in a lightweight environment - the real
package is still what runs in Docker. TestClient(app) is used without the
`with` context manager, which skips the startup event (db.init_schema()),
so these tests only exercise routing/auth wiring, not anything DB-backed.
"""

import sys
import types

if "easyocr" not in sys.modules:
    _fake_easyocr = types.ModuleType("easyocr")

    class _FakeReader:
        def __init__(self, *args, **kwargs):
            pass

        def readtext(self, *args, **kwargs):
            return []

    _fake_easyocr.Reader = _FakeReader
    sys.modules["easyocr"] = _fake_easyocr

import jwt
from fastapi.testclient import TestClient

from app import config
from app.api import JWT_ALGORITHM, _issue_token, app

client = TestClient(app)


def test_issue_token_roundtrips_user_claims():
    token = _issue_token(user_id=42, email="a@example.com", name="A")
    payload = jwt.decode(token, config.JWT_SECRET, algorithms=[JWT_ALGORITHM])
    assert payload["user_id"] == 42
    assert payload["email"] == "a@example.com"
    assert payload["name"] == "A"


def test_protected_endpoint_rejects_missing_token():
    response = client.get("/kpis")
    assert response.status_code in (401, 403)


def test_protected_endpoint_rejects_invalid_token():
    response = client.get("/kpis", headers={"Authorization": "Bearer not-a-real-token"})
    assert response.status_code == 401


def test_protected_endpoint_accepts_valid_token_shape():
    # No live DB here, so this can't assert a 200 - just that a well-formed
    # token clears auth and the request reaches the (DB-dependent) handler,
    # which then fails for infra reasons rather than an auth reason.
    # raise_server_exceptions=False turns that into a 500 response instead
    # of propagating the raw psycopg2 exception through the test.
    no_raise_client = TestClient(app, raise_server_exceptions=False)
    token = _issue_token(user_id=1, email="a@example.com", name=None)
    response = no_raise_client.get("/kpis", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 500


def test_signup_rejects_short_password():
    response = client.post(
        "/auth/signup", json={"email": "a@example.com", "password": "short"}
    )
    assert response.status_code == 422


def test_signup_rejects_invalid_email():
    response = client.post(
        "/auth/signup", json={"email": "not-an-email", "password": "longenough123"}
    )
    assert response.status_code == 422


def test_spending_by_period_rejects_bad_granularity():
    token = _issue_token(user_id=1, email="a@example.com", name=None)
    response = client.get(
        "/spending-by-period",
        params={"granularity": "fortnight"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 400
