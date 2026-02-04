import hashlib
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Generator

import pytest
from fastapi.testclient import TestClient

from resource_bundles.server.dependencies import get_storage
from resource_bundles.server.main import create_app
from resource_bundles.server.storage import InMemoryStorage, LocalFilesystemStorage
from resource_bundles.shared.models import Bundle, FileEntry


@pytest.fixture
def memory_storage() -> InMemoryStorage:
    return InMemoryStorage()


@pytest.fixture
def temp_storage_path() -> Generator[Path, None, None]:
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def filesystem_storage(temp_storage_path: Path) -> LocalFilesystemStorage:
    return LocalFilesystemStorage(temp_storage_path)


@pytest.fixture
def test_client(
    filesystem_storage: LocalFilesystemStorage,
) -> Generator[TestClient, None, None]:
    app = create_app()

    app.dependency_overrides[get_storage] = lambda: filesystem_storage

    with TestClient(app) as client:
        yield client

    app.dependency_overrides.clear()


@pytest.fixture
def test_client_with_memory_storage(
    memory_storage: InMemoryStorage,
) -> Generator[TestClient, None, None]:
    app = create_app()
    app.dependency_overrides[get_storage] = lambda: memory_storage

    with TestClient(app) as client:
        yield client

    app.dependency_overrides.clear()


@pytest.fixture
def sample_content() -> bytes:
    return b"Hello, World! This is test content."


@pytest.fixture
def sample_hash(sample_content: bytes) -> str:
    return hashlib.sha256(sample_content).hexdigest()


@pytest.fixture
def sample_file(tmp_path: Path, sample_content: bytes) -> tuple[Path, str, int]:
    file_path = tmp_path / "sample.txt"
    file_path.write_bytes(sample_content)

    hash_value = hashlib.sha256(sample_content).hexdigest()
    return file_path, hash_value, len(sample_content)


@pytest.fixture
def sample_files(tmp_path: Path) -> list[tuple[Path, str, int]]:
    files = []
    for i in range(5):
        content = f"File content {i} with some data".encode()
        path = tmp_path / f"file_{i}.txt"
        path.write_bytes(content)

        hash_value = hashlib.sha256(content).hexdigest()
        files.append((path, hash_value, len(content)))

    return files


@pytest.fixture
def sample_bundle() -> Bundle:
    return Bundle(
        id="a1b2c3d4e5f6",
        files=[
            FileEntry(
                path="config.yaml",
                hash="a" * 64,
                size=1024,
            ),
            FileEntry(
                path="models/weights.bin",
                hash="b" * 64,
                size=1048576,
            ),
        ],
        file_count=2,
        total_size=1049600,
        created_at=datetime.now(timezone.utc),
    )


@pytest.fixture
def sample_file_entry() -> FileEntry:
    return FileEntry(
        path="test.txt",
        hash="c" * 64,
        size=100,
    )
