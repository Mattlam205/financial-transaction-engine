from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.schemas import UserCreate, UserResponse


@pytest.mark.parametrize("length", [15, 128])
def test_registration_preserves_password_and_masks_it(length):
    password = "a" * (length - 1) + " "
    request = UserCreate(email="alice@EXAMPLE.COM", password=password)

    assert request.email == "alice@example.com"
    assert request.password.get_secret_value() == password
    assert password not in repr(request)
    assert password not in request.model_dump_json()


@pytest.mark.parametrize(
    "invalid",
    [
        {"email": "invalid"},
        {"password": "a" * 14},
        {"password": "a" * 129},
        {"password_hash": "client-supplied"},
        {"id": 42},
    ],
)
def test_registration_rejects_invalid_input(invalid):
    data = {"email": "alice@example.com", "password": "a long passphrase"}
    with pytest.raises(ValidationError) as error:
        UserCreate(**(data | invalid))

    assert error.value.errors()[0]["loc"] == tuple(invalid)


def test_response_only_exposes_public_user_fields():
    from app.models import User

    now = datetime.now(timezone.utc)
    user = User(id=1, email="alice@example.com", password_hash="private", created_at=now)
    response = UserResponse.model_validate(user)

    assert response.model_dump() == {
        "id": 1,
        "email": "alice@example.com",
        "created_at": now,
    }
