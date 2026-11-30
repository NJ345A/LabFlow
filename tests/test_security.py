from app.security import hash_password, verify_password


def test_hash_is_salted_and_verifies():
    h1, h2 = hash_password("secret"), hash_password("secret")
    assert h1 != h2  # different salts
    assert verify_password("secret", h1)
    assert not verify_password("wrong", h1)


def test_malformed_hash_is_rejected():
    assert not verify_password("anything", "garbage")