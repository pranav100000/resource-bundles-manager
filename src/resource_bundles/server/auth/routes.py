from typing import Annotated, Optional

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status

from resource_bundles.server.auth.models import (
    AuthResponse,
    UserCreate,
    UserLogin,
    UserResponse,
)
from resource_bundles.server.auth.service import AuthService

router = APIRouter(prefix="/auth", tags=["authentication"])

# This will be set by the dependency injection
_auth_service: Optional[AuthService] = None


def get_auth_service() -> AuthService:
    """Get the auth service instance."""
    if _auth_service is None:
        raise RuntimeError("Auth service not initialized")
    return _auth_service


def set_auth_service(service: AuthService) -> None:
    """Set the auth service instance (called during app startup)."""
    global _auth_service
    _auth_service = service


SESSION_COOKIE_NAME = "session"


async def get_current_user(
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
    session: Annotated[Optional[str], Cookie(alias=SESSION_COOKIE_NAME)] = None,
) -> Optional[UserResponse]:
    """Get the current authenticated user from session cookie."""
    if session is None:
        return None

    session_data = auth_service.verify_session_token(session)
    if session_data is None:
        return None

    user = auth_service.get_user_by_id(session_data.user_id)
    if user is None:
        return None

    return auth_service.user_to_response(user)


async def require_auth(
    current_user: Annotated[Optional[UserResponse], Depends(get_current_user)],
) -> UserResponse:
    """Dependency that requires authentication."""
    if current_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )
    return current_user


@router.post("/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def signup(
    user_data: UserCreate,
    response: Response,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> AuthResponse:
    """Register a new user."""
    user, error = auth_service.signup(
        username=user_data.username,
        email=user_data.email,
        password=user_data.password,
    )

    if error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error,
        )

    # Create session token and set cookie
    token = auth_service.create_session_token(user)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        max_age=AuthService.SESSION_MAX_AGE,
    )

    return AuthResponse(
        message="User created successfully",
        user=auth_service.user_to_response(user),
    )


@router.post("/login", response_model=AuthResponse)
async def login(
    credentials: UserLogin,
    response: Response,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> AuthResponse:
    """Login with username and password."""
    user, error = auth_service.login(
        username=credentials.username,
        password=credentials.password,
    )

    if error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=error,
        )

    # Create session token and set cookie
    token = auth_service.create_session_token(user)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        max_age=AuthService.SESSION_MAX_AGE,
    )

    return AuthResponse(
        message="Login successful",
        user=auth_service.user_to_response(user),
    )


@router.post("/logout", response_model=AuthResponse)
async def logout(response: Response) -> AuthResponse:
    """Logout the current user by clearing the session cookie."""
    response.delete_cookie(key=SESSION_COOKIE_NAME)
    return AuthResponse(message="Logged out successfully")


@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user: Annotated[UserResponse, Depends(require_auth)],
) -> UserResponse:
    """Get the current authenticated user's information."""
    return current_user
