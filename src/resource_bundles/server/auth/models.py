from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    """Request model for user registration."""

    username: str = Field(..., min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_]+$")
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)


class UserLogin(BaseModel):
    """Request model for user login."""

    username: str
    password: str


class UserResponse(BaseModel):
    """Response model for user data (without password)."""

    id: int
    username: str
    email: str
    created_at: datetime


class UserInDB(BaseModel):
    """Internal user model with password hash."""

    id: int
    username: str
    email: str
    password_hash: str
    created_at: datetime


class SessionData(BaseModel):
    """Session data stored in cookie."""

    user_id: int
    username: str
    created_at: datetime


class AuthResponse(BaseModel):
    """Response model for authentication endpoints."""

    message: str
    user: Optional[UserResponse] = None
