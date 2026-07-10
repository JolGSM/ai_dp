import pytest
from fastapi.testclient import TestClient
from jose import jwt

from app.core.config import settings
from app.main import app


@pytest.fixture()
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def auth_headers():
    token = jwt.encode({"user_id": 1}, settings.jwt_secret_key, algorithm="HS256")
    return {"Authorization": f"Bearer {token}"}
