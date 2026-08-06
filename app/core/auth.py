import bcrypt


def hash_password(password: str) -> str:
    """Hash a plaintext password with bcrypt. Never store the raw password."""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Check a plaintext password against a bcrypt hash from hash_password()."""
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
