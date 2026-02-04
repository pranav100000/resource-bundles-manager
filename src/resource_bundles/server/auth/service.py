import secrets
from datetime import datetime, timezone
from typing import Optional

import bcrypt
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from resource_bundles.server.auth.database import UserDatabase
from resource_bundles.server.auth.models import SessionData, UserInDB, UserResponse


class AuthService:
    """Authentication service handling signup, login, and session management."""

    SESSION_MAX_AGE = 60 * 60 * 24 * 7  # 7 days in seconds

    def __init__(self, user_db: UserDatabase, secret_key: str):
        self.user_db = user_db
        self.secret_key = secret_key
        self.serializer = URLSafeTimedSerializer(secret_key)

    def hash_password(self, password: str) -> str:
        """Hash a password using bcrypt."""
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")

    def verify_password(self, password: str, password_hash: str) -> bool:
        """Verify a password against its hash."""
        return bcrypt.checkpw(
            password.encode("utf-8"), password_hash.encode("utf-8")
        )

    def signup(
        self, username: str, email: str, password: str
    ) -> tuple[Optional[UserInDB], Optional[str]]:
        """
        Register a new user.
        Returns (user, None) on success, or (None, error_message) on failure.
        """
        # Check if username exists
        if self.user_db.username_exists(username):
            return None, "Username already exists"

        # Check if email exists
        if self.user_db.email_exists(email):
            return None, "Email already exists"

        # Hash password and create user
        password_hash = self.hash_password(password)
        user = self.user_db.create_user(username, email, password_hash)

        if user is None:
            return None, "Failed to create user"

        return user, None

    def login(
        self, username: str, password: str
    ) -> tuple[Optional[UserInDB], Optional[str]]:
        """
        Authenticate a user.
        Returns (user, None) on success, or (None, error_message) on failure.
        """
        user = self.user_db.get_user_by_username(username)

        if user is None:
            return None, "Invalid username or password"

        if not self.verify_password(password, user.password_hash):
            return None, "Invalid username or password"

        return user, None

    def create_session_token(self, user: UserInDB) -> str:
        """Create a signed session token for a user."""
        session_data = {
            "user_id": user.id,
            "username": user.username,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        return self.serializer.dumps(session_data)

    def verify_session_token(self, token: str) -> Optional[SessionData]:
        """Verify and decode a session token."""
        try:
            data = self.serializer.loads(token, max_age=self.SESSION_MAX_AGE)
            return SessionData(
                user_id=data["user_id"],
                username=data["username"],
                created_at=datetime.fromisoformat(data["created_at"]),
            )
        except (BadSignature, SignatureExpired):
            return None

    def get_user_by_id(self, user_id: int) -> Optional[UserInDB]:
        """Get a user by their ID."""
        return self.user_db.get_user_by_id(user_id)

    @staticmethod
    def user_to_response(user: UserInDB) -> UserResponse:
        """Convert a UserInDB to a UserResponse (without password)."""
        return UserResponse(
            id=user.id,
            username=user.username,
            email=user.email,
            created_at=user.created_at,
        )


def generate_secret_key() -> str:
    """Generate a random secret key."""
    return secrets.token_hex(32)
