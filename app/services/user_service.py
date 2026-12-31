from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import User
from app.schemas import UserCreate
from app.security import hash_password


class EmailAlreadyRegisteredError(Exception):
    """The email is already associated with a user."""


def register_user(db: Session, data: UserCreate) -> User:
    """Register a user in a new transaction on an idle session."""
    statement = (
        insert(User)
        .values(email=data.email, password_hash=hash_password(data.password))
        .on_conflict_do_nothing(index_elements=[User.email])
        .returning(User)
    )

    with db.begin():
        user = db.scalar(statement)
        if user is None:
            raise EmailAlreadyRegisteredError("Email already registered")

    return user
