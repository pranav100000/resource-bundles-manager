import os

DEFAULT_SERVER_URL = "http://localhost:8000"


def get_server_url() -> str:
    return os.environ.get("BUNDLE_SERVER_URL", DEFAULT_SERVER_URL)
