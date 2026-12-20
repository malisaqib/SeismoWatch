"""Passwords and sign-in tokens.

Passwords are stored as PBKDF2-SHA256 hashes: `pbkdf2_sha256$iterations$salt$digest`.
A sign-in token is the user's ID and an expiry time, signed with APP_SECRET_KEY
so it cannot be changed without the key. Leave APP_SECRET_KEY empty in .env to
get a new random key each time the API starts, which signs everyone out.
"""

import base64
import hashlib
import hmac
import json
import os
import secrets
import time

PASSWORD_HASH_ITERATIONS = 600_000
TOKEN_LIFETIME_SECONDS = 12 * 60 * 60
SECRET_KEY = (os.getenv("APP_SECRET_KEY") or secrets.token_hex(32)).encode("utf-8")


def _encode(raw):
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _decode(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def hash_password(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PASSWORD_HASH_ITERATIONS)
    return f"pbkdf2_sha256${PASSWORD_HASH_ITERATIONS}${_encode(salt)}${_encode(digest)}"


def verify_password(password, stored_hash):
    try:
        scheme, iterations, salt, digest = stored_hash.split("$")
        if scheme != "pbkdf2_sha256":
            return False
        expected = _decode(digest)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), _decode(salt), int(iterations))
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(actual, expected)


def _sign(payload):
    return _encode(hmac.new(SECRET_KEY, payload.encode("ascii"), hashlib.sha256).digest())


def make_token(user_id):
    expires = int(time.time()) + TOKEN_LIFETIME_SECONDS
    payload = _encode(json.dumps({"uid": user_id, "exp": expires}).encode("utf-8"))
    return f"{payload}.{_sign(payload)}"


def read_token(token):
    """The user ID in a valid token, or None if it was changed or has expired."""
    payload, _, signature = token.partition(".")
    if not payload or not hmac.compare_digest(signature, _sign(payload)):
        return None
    try:
        data = json.loads(_decode(payload))
        user_id, expires = int(data["uid"]), int(data["exp"])
    except (ValueError, KeyError, TypeError):
        return None
    return user_id if expires > time.time() else None
