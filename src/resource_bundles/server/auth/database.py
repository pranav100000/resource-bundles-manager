import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Optional

from resource_bundles.server.auth.models import UserInDB


class UserDatabase:
    """SQLite database for user storage."""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._init_db()

    def _init_db(self) -> None:
        """Initialize the database schema."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_users_username ON users(username)"
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)")
            conn.commit()

    @contextmanager
    def _get_connection(self) -> Iterator[sqlite3.Connection]:
        """Get a database connection."""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def create_user(
        self, username: str, email: str, password_hash: str
    ) -> Optional[UserInDB]:
        """Create a new user. Returns None if username or email already exists."""
        created_at = datetime.now(timezone.utc).isoformat()

        with self._get_connection() as conn:
            try:
                cursor = conn.execute(
                    """
                    INSERT INTO users (username, email, password_hash, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (username, email, password_hash, created_at),
                )
                conn.commit()

                return UserInDB(
                    id=cursor.lastrowid,
                    username=username,
                    email=email,
                    password_hash=password_hash,
                    created_at=datetime.fromisoformat(created_at),
                )
            except sqlite3.IntegrityError:
                return None

    def get_user_by_username(self, username: str) -> Optional[UserInDB]:
        """Get a user by username."""
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE username = ?", (username,)
            ).fetchone()

            if row is None:
                return None

            return UserInDB(
                id=row["id"],
                username=row["username"],
                email=row["email"],
                password_hash=row["password_hash"],
                created_at=datetime.fromisoformat(row["created_at"]),
            )

    def get_user_by_id(self, user_id: int) -> Optional[UserInDB]:
        """Get a user by ID."""
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE id = ?", (user_id,)
            ).fetchone()

            if row is None:
                return None

            return UserInDB(
                id=row["id"],
                username=row["username"],
                email=row["email"],
                password_hash=row["password_hash"],
                created_at=datetime.fromisoformat(row["created_at"]),
            )

    def get_user_by_email(self, email: str) -> Optional[UserInDB]:
        """Get a user by email."""
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE email = ?", (email,)
            ).fetchone()

            if row is None:
                return None

            return UserInDB(
                id=row["id"],
                username=row["username"],
                email=row["email"],
                password_hash=row["password_hash"],
                created_at=datetime.fromisoformat(row["created_at"]),
            )

    def username_exists(self, username: str) -> bool:
        """Check if a username already exists."""
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT 1 FROM users WHERE username = ?", (username,)
            ).fetchone()
            return row is not None

    def email_exists(self, email: str) -> bool:
        """Check if an email already exists."""
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT 1 FROM users WHERE email = ?", (email,)
            ).fetchone()
            return row is not None
