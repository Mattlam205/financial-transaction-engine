import pytest
from argon2.exceptions import InvalidHashError
from pydantic import SecretStr

from app.schemas import UserCreate
from app.security import hash_password, verify_password


def test_registration_password_round_trip():
    request = UserCreate(email="alice@example.com", password="a long passphrase ")
    stored = hash_password(request.password)

    assert stored.startswith("$argon2id$")
    assert len(stored) <= 255
    assert verify_password(request.password, stored)
    assert not verify_password(SecretStr("a long passphrase"), stored)


def test_same_password_gets_distinct_salts():
    password = SecretStr("same test password")
    first = hash_password(password)
    second = hash_password(password)

    # Argon2 encoded format: $algorithm$version$parameters$salt$hash
    assert first.split("$")[4] != second.split("$")[4]
    assert verify_password(password, first)
    assert verify_password(password, second)


def test_invalid_stored_hash_is_not_a_password_mismatch():
    with pytest.raises(InvalidHashError):
        verify_password(SecretStr("a long passphrase"), "invalid-hash")
