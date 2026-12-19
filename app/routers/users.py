import base64
import hashlib
import secrets

from fastapi import APIRouter, HTTPException

from app.authorization import require_actor
from app.current_user import CurrentUserId
from app.database import get_cursor, insert_row, update_row
from app.schemas.users import User, UserChanges, UserInput

router = APIRouter(tags=["Users"])

PASSWORD_HASH_ITERATIONS = 600_000

USER_SELECT = """
    SELECT user_id, org_id, full_name, email, role, is_active, created_at
      FROM SystemUser
"""


def hash_password(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_HASH_ITERATIONS
    )
    salt_text = base64.urlsafe_b64encode(salt).decode("ascii").rstrip("=")
    digest_text = base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")
    return f"pbkdf2_sha256${PASSWORD_HASH_ITERATIONS}${salt_text}${digest_text}"


def fetch_user(cursor, user_id):
    cursor.execute(f"{USER_SELECT} WHERE user_id = %s", (user_id,))
    user = cursor.fetchone()
    if user is None:
        raise HTTPException(404, "User not found.")
    return user


@router.get("/users", response_model=list[User])
def list_users(user_id: CurrentUserId):
    with get_cursor(user_id) as cursor:
        require_actor(cursor, user_id, {"Admin"})
        cursor.execute(f"{USER_SELECT} ORDER BY full_name, user_id")
        return cursor.fetchall()


@router.post("/users", response_model=User, status_code=201)
def create_user(data: UserInput, user_id: CurrentUserId):
    with get_cursor(user_id) as cursor:
        require_actor(cursor, user_id, {"Admin"})
        values = data.model_dump(exclude={"password"})
        values["password_hash"] = hash_password(data.password.get_secret_value())
        new_user_id = insert_row(cursor, "SystemUser", values)
        return fetch_user(cursor, new_user_id)


@router.get("/users/{target_user_id}", response_model=User)
def get_user(target_user_id: int, user_id: CurrentUserId):
    with get_cursor(user_id) as cursor:
        require_actor(cursor, user_id, {"Admin"})
        return fetch_user(cursor, target_user_id)


@router.patch("/users/{target_user_id}", response_model=User)
def update_user(target_user_id: int, data: UserChanges, user_id: CurrentUserId):
    with get_cursor(user_id) as cursor:
        require_actor(cursor, user_id, {"Admin"})
        existing = fetch_user(cursor, target_user_id)
        changes = data.model_dump(exclude_unset=True, exclude={"password"})

        if "password" in data.model_fields_set:
            if data.password is None:
                raise HTTPException(422, "Password cannot be null.")
            changes["password_hash"] = hash_password(data.password.get_secret_value())

        role = changes.get("role", existing["role"])
        org_id = changes.get("org_id", existing["org_id"])
        if role != "Admin" and org_id is None:
            raise HTTPException(
                422, "Organization Coordinators and Field Officers need an organization."
            )

        update_row(cursor, "SystemUser", {"user_id": target_user_id}, changes)
        return fetch_user(cursor, target_user_id)
