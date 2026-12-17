"""Who is making the request.

There is no login yet, so the user ID comes from the X-User-Id header and is
trusted as it is. When accounts are ready (pack 2), check the login here. The
routes do not need to change.
"""

from typing import Annotated

from fastapi import Depends, Header


def get_current_user_id(x_user_id: Annotated[int | None, Header(gt=0)] = None):
    return x_user_id


CurrentUserId = Annotated[int | None, Depends(get_current_user_id)]
