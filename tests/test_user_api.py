import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.main import app
from app.models import User
from app.security import verify_password


@pytest.fixture
def client(db_session):
    def get_test_db():
        # Share only the fixture's connection, never a session across requests.
        with Session(
            bind=db_session.get_bind(),
            autoflush=False,
            join_transaction_mode="create_savepoint",
        ) as session:
            yield session

    app.dependency_overrides[get_db] = get_test_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        del app.dependency_overrides[get_db]


def test_register_user(client, db_session):
    data = {"email": "alice@EXAMPLE.COM", "password": "a test passphrase"}
    response = client.post("/users", json=data)

    assert response.status_code == 201
    body = response.json()
    assert set(body) == {"id", "email", "created_at"}
    assert body["email"] == "alice@example.com"
    user = db_session.get(User, body["id"])
    assert verify_password(SecretStr(data["password"]), user.password_hash)


def test_duplicate_registration(client, db_session):
    data = {"email": "alice@example.com", "password": "a test passphrase"}
    assert client.post("/users", json=data).status_code == 201
    response = client.post("/users", json=data)

    assert response.status_code == 409
    assert response.json() == {"detail": "Email already registered"}
    assert db_session.scalars(select(User.email)).one() == data["email"]


@pytest.mark.parametrize("data", [
    {"email": "alice@example.com", "password": "too-short"},
    {"password": "a test passphrase"},
    {"email": "invalid", "password": "a test passphrase"},
    {"email": "alice@example.com", "password": "a test passphrase", "id": 1},
])
def test_invalid_registration_hides_input(client, db_session, data):
    response = client.post("/users", json=data)

    assert response.status_code == 422
    assert data["password"] not in response.text
    assert all("input" not in error for error in response.json()["detail"])
    assert db_session.scalar(select(User.id)) is None
