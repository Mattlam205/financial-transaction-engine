import pytest
from sqlalchemy import select

from app.models import User
from app.schemas import UserCreate, UserResponse
from app.security import verify_password
from app.services.user_service import EmailAlreadyRegisteredError, register_user


def test_registration_persists_hash_and_returns_user(db_session):
    data = UserCreate(email="alice@EXAMPLE.COM", password="first test passphrase")
    user = register_user(db_session, data)

    assert not db_session.in_transaction()
    response = UserResponse.model_validate(user)
    assert response.email == "alice@example.com"
    stored = db_session.scalars(select(User.password_hash)).one()
    assert stored != data.password.get_secret_value()
    assert verify_password(data.password, stored)


def test_duplicate_registration_preserves_user_and_session(db_session):
    original = UserCreate(email="alice@example.com", password="first test passphrase")
    duplicate = UserCreate(email="alice@EXAMPLE.COM", password="other test passphrase")
    register_user(db_session, original)

    with pytest.raises(EmailAlreadyRegisteredError):
        register_user(db_session, duplicate)

    assert not db_session.in_transaction()
    stored = db_session.scalars(select(User.password_hash)).one()
    assert verify_password(original.password, stored)
    assert not verify_password(duplicate.password, stored)
