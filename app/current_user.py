"""Who is making the request.

The screens sign in with POST /auth/login and send the token they get back as
`Authorization: Bearer <token>`. A request with no token has no user: reading
is allowed, and routes that need a user reject it with require_actor.
In http://localhost:8000/docs, paste the token into the Authorize button.
"""

from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.security import read_token

bearer_token = HTTPBearer(auto_error=False, description="The token from POST /auth/login.")


def get_current_user_id(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_token)],
):
    if credentials is None:
        return None
    user_id = read_token(credentials.credentials.strip())
    if user_id is None:
        raise HTTPException(401, "Your sign-in has expired. Sign in again.")
    return user_id


CurrentUserId = Annotated[int | None, Depends(get_current_user_id)]
