from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from pydantic import SecretStr


_hasher = PasswordHasher()


def hash_password(password: SecretStr) -> str:
    return _hasher.hash(password.get_secret_value())


def verify_password(password: SecretStr, password_hash: str) -> bool:
    """Return False for a mismatch. Let invalid stored hashes surface as errors."""
    try:
        return _hasher.verify(password_hash, password.get_secret_value())
    except VerifyMismatchError:
        return False
