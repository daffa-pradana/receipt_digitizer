from app.core.auth import hash_password, verify_password


def test_hash_password_does_not_store_plaintext():
    password_hash = hash_password("correct horse battery staple")
    assert password_hash != "correct horse battery staple"


def test_verify_password_accepts_correct_password():
    password_hash = hash_password("correct horse battery staple")
    assert verify_password("correct horse battery staple", password_hash) is True


def test_verify_password_rejects_wrong_password():
    password_hash = hash_password("correct horse battery staple")
    assert verify_password("wrong password", password_hash) is False


def test_hash_password_is_salted_and_not_deterministic():
    # Same password hashed twice should produce different hashes (random
    # salt per bcrypt.gensalt() call) - both must still verify correctly.
    first = hash_password("same password")
    second = hash_password("same password")
    assert first != second
    assert verify_password("same password", first) is True
    assert verify_password("same password", second) is True
