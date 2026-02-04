"""End-to-end tests for authentication flows."""

import subprocess
import tempfile
import time

import httpx
import pytest


@pytest.fixture(scope="module")
def auth_server_process():
    """Start a server instance for auth testing."""
    with tempfile.TemporaryDirectory() as storage_dir:
        process = subprocess.Popen(
            [
                "uv",
                "run",
                "uvicorn",
                "resource_bundles.server.main:app",
                "--port",
                "8766",
            ],
            env={
                **dict(__import__("os").environ),
                "STORAGE_PATH": storage_dir,
                "DB_PATH": f"{storage_dir}/users.db",
                "SECRET_KEY": "test-secret-key-for-e2e-testing-only",
            },
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        # Wait for server to start
        for _ in range(20):
            try:
                response = httpx.get("http://localhost:8766/bundles", timeout=1)
                if response.status_code == 200:
                    break
            except httpx.ConnectError:
                time.sleep(0.3)
        else:
            process.kill()
            stdout, stderr = process.communicate()
            pytest.fail(f"Server failed to start.\nstdout: {stdout.decode()}\nstderr: {stderr.decode()}")

        yield "http://localhost:8766"

        process.terminate()
        process.wait(timeout=5)


class TestSignupFlow:
    """Test user registration flow."""

    def test_signup_success(self, auth_server_process: str):
        """Test successful user signup."""
        server_url = auth_server_process

        with httpx.Client(base_url=server_url) as client:
            response = client.post(
                "/auth/signup",
                json={
                    "username": "testuser1",
                    "email": "testuser1@example.com",
                    "password": "securepassword123",
                },
            )

            assert response.status_code == 201
            data = response.json()
            assert data["message"] == "User created successfully"
            assert data["user"]["username"] == "testuser1"
            assert data["user"]["email"] == "testuser1@example.com"
            assert "id" in data["user"]
            assert "created_at" in data["user"]

            # Check that session cookie is set
            assert "session" in response.cookies

    def test_signup_duplicate_username(self, auth_server_process: str):
        """Test signup with duplicate username fails."""
        server_url = auth_server_process

        with httpx.Client(base_url=server_url) as client:
            # First signup
            client.post(
                "/auth/signup",
                json={
                    "username": "duplicateuser",
                    "email": "duplicate1@example.com",
                    "password": "securepassword123",
                },
            )

            # Second signup with same username
            response = client.post(
                "/auth/signup",
                json={
                    "username": "duplicateuser",
                    "email": "duplicate2@example.com",
                    "password": "securepassword123",
                },
            )

            assert response.status_code == 400
            assert "Username already exists" in response.json()["detail"]

    def test_signup_duplicate_email(self, auth_server_process: str):
        """Test signup with duplicate email fails."""
        server_url = auth_server_process

        with httpx.Client(base_url=server_url) as client:
            # First signup
            client.post(
                "/auth/signup",
                json={
                    "username": "emailuser1",
                    "email": "duplicate@example.com",
                    "password": "securepassword123",
                },
            )

            # Second signup with same email
            response = client.post(
                "/auth/signup",
                json={
                    "username": "emailuser2",
                    "email": "duplicate@example.com",
                    "password": "securepassword123",
                },
            )

            assert response.status_code == 400
            assert "Email already exists" in response.json()["detail"]

    def test_signup_invalid_username(self, auth_server_process: str):
        """Test signup with invalid username format."""
        server_url = auth_server_process

        with httpx.Client(base_url=server_url) as client:
            response = client.post(
                "/auth/signup",
                json={
                    "username": "invalid user!",  # Contains space and special char
                    "email": "invalid@example.com",
                    "password": "securepassword123",
                },
            )

            assert response.status_code == 422  # Validation error

    def test_signup_short_password(self, auth_server_process: str):
        """Test signup with too short password."""
        server_url = auth_server_process

        with httpx.Client(base_url=server_url) as client:
            response = client.post(
                "/auth/signup",
                json={
                    "username": "shortpwduser",
                    "email": "shortpwd@example.com",
                    "password": "short",  # Less than 8 characters
                },
            )

            assert response.status_code == 422  # Validation error

    def test_signup_invalid_email(self, auth_server_process: str):
        """Test signup with invalid email format."""
        server_url = auth_server_process

        with httpx.Client(base_url=server_url) as client:
            response = client.post(
                "/auth/signup",
                json={
                    "username": "invalidemail",
                    "email": "not-an-email",
                    "password": "securepassword123",
                },
            )

            assert response.status_code == 422  # Validation error


class TestLoginFlow:
    """Test user login flow."""

    def test_login_success(self, auth_server_process: str):
        """Test successful login."""
        server_url = auth_server_process

        with httpx.Client(base_url=server_url) as client:
            # First create a user
            client.post(
                "/auth/signup",
                json={
                    "username": "loginuser",
                    "email": "loginuser@example.com",
                    "password": "securepassword123",
                },
            )

            # Then login
            response = client.post(
                "/auth/login",
                json={
                    "username": "loginuser",
                    "password": "securepassword123",
                },
            )

            assert response.status_code == 200
            data = response.json()
            assert data["message"] == "Login successful"
            assert data["user"]["username"] == "loginuser"
            assert "session" in response.cookies

    def test_login_wrong_password(self, auth_server_process: str):
        """Test login with wrong password."""
        server_url = auth_server_process

        with httpx.Client(base_url=server_url) as client:
            # First create a user
            client.post(
                "/auth/signup",
                json={
                    "username": "wrongpwduser",
                    "email": "wrongpwd@example.com",
                    "password": "securepassword123",
                },
            )

            # Try login with wrong password
            response = client.post(
                "/auth/login",
                json={
                    "username": "wrongpwduser",
                    "password": "wrongpassword",
                },
            )

            assert response.status_code == 401
            assert "Invalid username or password" in response.json()["detail"]

    def test_login_nonexistent_user(self, auth_server_process: str):
        """Test login with non-existent username."""
        server_url = auth_server_process

        with httpx.Client(base_url=server_url) as client:
            response = client.post(
                "/auth/login",
                json={
                    "username": "nonexistentuser",
                    "password": "somepassword123",
                },
            )

            assert response.status_code == 401
            assert "Invalid username or password" in response.json()["detail"]


class TestLogoutFlow:
    """Test user logout flow."""

    def test_logout_success(self, auth_server_process: str):
        """Test successful logout."""
        server_url = auth_server_process

        with httpx.Client(base_url=server_url) as client:
            # First create and login a user
            signup_response = client.post(
                "/auth/signup",
                json={
                    "username": "logoutuser",
                    "email": "logoutuser@example.com",
                    "password": "securepassword123",
                },
            )
            assert "session" in signup_response.cookies

            # Logout
            response = client.post("/auth/logout")

            assert response.status_code == 200
            assert response.json()["message"] == "Logged out successfully"

    def test_logout_clears_session(self, auth_server_process: str):
        """Test that logout clears the session and /me returns 401."""
        server_url = auth_server_process

        with httpx.Client(base_url=server_url) as client:
            # Create and login a user
            client.post(
                "/auth/signup",
                json={
                    "username": "logoutclearuser",
                    "email": "logoutclear@example.com",
                    "password": "securepassword123",
                },
            )

            # Verify we can access /me
            me_response = client.get("/auth/me")
            assert me_response.status_code == 200

            # Logout
            client.post("/auth/logout")

            # Verify we can't access /me anymore
            me_response = client.get("/auth/me")
            assert me_response.status_code == 401


class TestMeEndpoint:
    """Test the /auth/me endpoint."""

    def test_me_authenticated(self, auth_server_process: str):
        """Test /me with authenticated user."""
        server_url = auth_server_process

        with httpx.Client(base_url=server_url) as client:
            # Create and login a user
            client.post(
                "/auth/signup",
                json={
                    "username": "meuser",
                    "email": "meuser@example.com",
                    "password": "securepassword123",
                },
            )

            # Get current user
            response = client.get("/auth/me")

            assert response.status_code == 200
            data = response.json()
            assert data["username"] == "meuser"
            assert data["email"] == "meuser@example.com"
            assert "id" in data
            assert "created_at" in data

    def test_me_unauthenticated(self, auth_server_process: str):
        """Test /me without authentication."""
        server_url = auth_server_process

        with httpx.Client(base_url=server_url) as client:
            response = client.get("/auth/me")

            assert response.status_code == 401
            assert "Authentication required" in response.json()["detail"]

    def test_me_invalid_session(self, auth_server_process: str):
        """Test /me with invalid session cookie."""
        server_url = auth_server_process

        with httpx.Client(base_url=server_url) as client:
            # Set an invalid session cookie
            client.cookies.set("session", "invalid-session-token")
            response = client.get("/auth/me")

            assert response.status_code == 401


class TestSessionPersistence:
    """Test session persistence across requests."""

    def test_session_persists_after_login(self, auth_server_process: str):
        """Test that session persists across multiple requests."""
        server_url = auth_server_process

        with httpx.Client(base_url=server_url) as client:
            # Create user
            client.post(
                "/auth/signup",
                json={
                    "username": "persistuser",
                    "email": "persist@example.com",
                    "password": "securepassword123",
                },
            )

            # Make multiple requests to /me
            for _ in range(3):
                response = client.get("/auth/me")
                assert response.status_code == 200
                assert response.json()["username"] == "persistuser"

    def test_login_updates_session(self, auth_server_process: str):
        """Test that logging in updates the session."""
        server_url = auth_server_process

        with httpx.Client(base_url=server_url) as client:
            # Create first user
            client.post(
                "/auth/signup",
                json={
                    "username": "sessionuser1",
                    "email": "session1@example.com",
                    "password": "securepassword123",
                },
            )

            # Verify first user
            response = client.get("/auth/me")
            assert response.json()["username"] == "sessionuser1"

            # Logout
            client.post("/auth/logout")

            # Create second user (in a different client to avoid cookie sharing)
            with httpx.Client(base_url=server_url) as client2:
                client2.post(
                    "/auth/signup",
                    json={
                        "username": "sessionuser2",
                        "email": "session2@example.com",
                        "password": "securepassword123",
                    },
                )

            # Login as second user
            client.post(
                "/auth/login",
                json={
                    "username": "sessionuser2",
                    "password": "securepassword123",
                },
            )

            # Verify second user
            response = client.get("/auth/me")
            assert response.json()["username"] == "sessionuser2"


class TestFullAuthWorkflow:
    """Test complete authentication workflows."""

    def test_full_signup_logout_login_flow(self, auth_server_process: str):
        """Test complete flow: signup -> logout -> login -> me -> logout."""
        server_url = auth_server_process

        with httpx.Client(base_url=server_url) as client:
            # Step 1: Signup
            signup_response = client.post(
                "/auth/signup",
                json={
                    "username": "fullflowuser",
                    "email": "fullflow@example.com",
                    "password": "securepassword123",
                },
            )
            assert signup_response.status_code == 201
            user_id = signup_response.json()["user"]["id"]

            # Step 2: Verify we're logged in
            me_response = client.get("/auth/me")
            assert me_response.status_code == 200
            assert me_response.json()["id"] == user_id

            # Step 3: Logout
            logout_response = client.post("/auth/logout")
            assert logout_response.status_code == 200

            # Step 4: Verify we're logged out
            me_response = client.get("/auth/me")
            assert me_response.status_code == 401

            # Step 5: Login again
            login_response = client.post(
                "/auth/login",
                json={
                    "username": "fullflowuser",
                    "password": "securepassword123",
                },
            )
            assert login_response.status_code == 200

            # Step 6: Verify we're logged in again
            me_response = client.get("/auth/me")
            assert me_response.status_code == 200
            assert me_response.json()["id"] == user_id

            # Step 7: Final logout
            logout_response = client.post("/auth/logout")
            assert logout_response.status_code == 200
