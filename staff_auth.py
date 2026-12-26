import os
import secrets

from fastapi import Depends, HTTPException
from fastapi.security import (
    HTTPBasic,
    HTTPBasicCredentials
)
from dotenv import load_dotenv

load_dotenv()

security = HTTPBasic()

STAFF_USERNAME = os.getenv("STAFF_USERNAME")
STAFF_PASSWORD = os.getenv("STAFF_PASSWORD")


def verify_staff(
    credentials: HTTPBasicCredentials = Depends(security)
):

    if not STAFF_USERNAME or not STAFF_PASSWORD:
        raise HTTPException(
            status_code=503,
            detail="Staff account is not configured"
        )

    username_correct = secrets.compare_digest(
        credentials.username.encode("utf-8"),
        STAFF_USERNAME.encode("utf-8")
    )

    password_correct = secrets.compare_digest(
        credentials.password.encode("utf-8"),
        STAFF_PASSWORD.encode("utf-8")
    )

    if not (username_correct and password_correct):
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Basic"}
        )

    return STAFF_USERNAME
