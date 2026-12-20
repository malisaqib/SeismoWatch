"""Sign in with an email and password, and find out who is signed in."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, SecretStr

from app.authorization import require_actor
from app.current_user import CurrentUserId
from app.database import get_cursor
from app.schemas.users import User
from app.security import make_token, verify_password

router = APIRouter(prefix="/auth", tags=["Sign in"])

USER_COLUMNS = "user_id, org_id, full_name, email, role, is_active, created_at"


class SignInInput(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: SecretStr = Field(min_length=1, max_length=128)


class SignedIn(BaseModel):
    token: str
    user: User


@router.post("/login", response_model=SignedIn)
def sign_in(data: SignInInput):
    with get_cursor() as cursor:
        cursor.execute(
            f"SELECT {USER_COLUMNS}, password_hash FROM SystemUser WHERE email = %s",
            (data.email.strip(),),
        )
        user = cursor.fetchone()
    # The same message either way, so the form does not reveal which emails exist.
    if user is None or not verify_password(data.password.get_secret_value(), user["password_hash"]):
        raise HTTPException(401, "Wrong email or password.")
    if not user["is_active"]:
        raise HTTPException(403, "This account has been deactivated.")
    del user["password_hash"]
    return {"token": make_token(user["user_id"]), "user": user}


@router.get("/me", response_model=User)
def who_am_i(user_id: CurrentUserId):
    with get_cursor() as cursor:
        require_actor(cursor, user_id)
        cursor.execute(f"SELECT {USER_COLUMNS} FROM SystemUser WHERE user_id = %s", (user_id,))
        return cursor.fetchone()
