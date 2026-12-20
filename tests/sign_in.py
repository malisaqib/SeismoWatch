"""Headers that sign a test request in as a user, without going through the login form."""

from app.security import make_token


def signed_in(user_id):
    return {"Authorization": f"Bearer {make_token(int(user_id))}"}
