import hmac
import os
import re
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from database.db_service import db

router = APIRouter()
_DUMMY_HASH = hash_password("timing-equaliser")

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=254)
    password: str = Field(..., min_length=8, max_length=128)
    role: str = Field(default="applicant")
    invite_code: str = Field(default="")


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=254)
    password: str = Field(..., min_length=1, max_length=128)


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest):
    email = payload.email.strip().lower()
    if not EMAIL_RE.match(email):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid email format")

    role = payload.role.strip().lower()
    if role not in ("applicant", "interviewer"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid role")

    if role == "interviewer":
        expected_code = os.getenv("INTERVIEWER_INVITE_CODE", "").strip()
        if not expected_code or not hmac.compare_digest(payload.invite_code, expected_code):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Valid invite code required for interviewer registration",
            )

    pw_hash = hash_password(payload.password)
    if not db.create_user(email, pw_hash, role=role):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Account already exists")

    token = create_access_token(subject=email, role=role)
    return {"status": "success", "access_token": token, "token_type": "bearer", "role": role, "email": email}


@router.post("/login")
async def login(payload: LoginRequest):
    email = payload.email.strip().lower()
    user = db.get_user_by_email(email)
    valid = verify_password(payload.password, user["password_hash"] if user else _DUMMY_HASH)
    if not user or not valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    token = create_access_token(subject=user["email"], role=user["role"])
    return {
        "status": "success",
        "access_token": token,
        "token_type": "bearer",
        "role": user["role"],
        "email": user["email"],
    }


@router.get("/me")
async def me(user: dict = Depends(get_current_user)):
    return {"status": "success", "user": {"email": user["sub"], "role": user["role"]}}
