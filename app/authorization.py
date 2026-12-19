"""Helpers for checking the active account associated with a request."""

from fastapi import HTTPException


def require_actor(cursor, user_id, roles=None):
    if user_id is None:
        raise HTTPException(401, "A signed-in user is required.")

    cursor.execute(
        """SELECT user_id, org_id, role, is_active
             FROM SystemUser
            WHERE user_id = %s""",
        (user_id,),
    )
    actor = cursor.fetchone()
    if actor is None or not actor["is_active"]:
        raise HTTPException(401, "The user account is not active.")
    if roles is not None and actor["role"] not in roles:
        raise HTTPException(403, "This action is not allowed for this user role.")
    return actor
