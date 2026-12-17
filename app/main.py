"""SeismoWatch API. Start it with: uvicorn app.main:app --reload"""

import importlib
import logging
import pkgutil

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from mysql.connector import Error as MySQLError
from mysql.connector import errorcode

from app import routers
from app.database import get_cursor

logger = logging.getLogger(__name__)

RULE_ERROR_STATE = "45000"  # raised with SIGNAL by our triggers and procedures
CONSTRAINT_MESSAGES = {
    errorcode.ER_DUP_ENTRY: "This record already exists.",
    errorcode.ER_NO_REFERENCED_ROW_2: "A linked record does not exist.",
    errorcode.ER_ROW_IS_REFERENCED_2: "Other records still use this one.",
    errorcode.ER_CHECK_CONSTRAINT_VIOLATED: "A value is outside the allowed range.",
    errorcode.ER_BAD_NULL_ERROR: "A required value is missing.",
    errorcode.ER_DATA_TOO_LONG: "A value is too long.",
    errorcode.ER_WARN_DATA_OUT_OF_RANGE: "A number is too large or too small.",
}

app = FastAPI(title="SeismoWatch API")

# Any file in app/routers that defines `router` is added automatically.
for module_info in pkgutil.iter_modules(routers.__path__):
    module = importlib.import_module(f"{routers.__name__}.{module_info.name}")
    app.include_router(module.router)


@app.exception_handler(MySQLError)
def handle_database_error(request: Request, error: MySQLError):
    if error.sqlstate == RULE_ERROR_STATE:
        return JSONResponse(status_code=400, content={"detail": error.msg})
    if error.errno in CONSTRAINT_MESSAGES:
        detail = f"{CONSTRAINT_MESSAGES[error.errno]} ({error.msg})"
        return JSONResponse(status_code=400, content={"detail": detail})
    logger.error("Database error on %s %s: %s", request.method, request.url.path, error)
    if error.errno == errorcode.ER_NO_SUCH_TABLE:
        detail = "This part of the database has not been built yet."
        return JSONResponse(status_code=503, content={"detail": detail})
    return JSONResponse(status_code=503, content={"detail": "The database is not available."})


@app.get("/health", tags=["Health"])
def health():
    with get_cursor() as cursor:
        cursor.execute("SELECT DATABASE() AS name")
        return {"status": "ok", "database": cursor.fetchone()["name"]}
