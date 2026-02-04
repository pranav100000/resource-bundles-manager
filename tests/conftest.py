import hashlib
import io
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import BinaryIO, Generator, Iterator

import pytest
from fastapi.testclient import TestClient

from resource_bundles.server.dependencies import get_storage
from resource_bundles.server.main import create_app
from resource_bundles.server.storage import LocalFilesystemStorage, StorageBackend
from resource_bundles.shared.exceptions import (
    BlobNotFoundError,
    BundleNotFoundError,
    HashMismatchError,
    MissingBlobsError,
)
from resource_bundles.shared.models import Bundle, BundleSummary, FileEntry


class InMemoryStorage(StorageBackend):
    def __init__(self):
        self.blobs: dict[str, bytes] = {}
        self.bundles: dict[str, Bundle] = {}

    def blob_exists(self, hash_value: str) -> bool:
        return hash_value in self.blobs

    def check_blobs(self, hashes: list[str]) -> dict[str, bool]:
        return {h: h in self.blobs for h in hashes}

    def store_blob(self, hash_value: str, content: BinaryIO) -> int:
        if hash_value in self.blobs:
            return len(self.blobs[hash_value])

        data = content.read()
        actual_hash = hashlib.sha256(data).hexdigest()

        if actual_hash != hash_value:
            raise HashMismatchError(expected=hash_value, actual=actual_hash)

        self.blobs[hash_value] = data
        return len(data)

    @contextmanager
    def read_blob(self, hash_value: str) -> Iterator[BinaryIO]:
        if hash_value not in self.blobs:
            raise BlobNotFoundError(hash_value)
        yield io.BytesIO(self.blobs[hash_value])

    def store_bundle(self, bundle: Bundle) -> None:
        missing = []
        for file in bundle.files:
            if file.hash not in self.blobs:
                missing.append((file.hash, file.path))

        if missing:
            raise MissingBlobsError(missing)

        self.bundles[bundle.id] = bundle

    def get_bundle(self, bundle_id: str) -> Bundle:
        if bundle_id not in self.bundles:
            raise BundleNotFoundError(bundle_id)
        return self.bundles[bundle_id]

    def list_bundles(self) -> list[BundleSummary]:
        summaries = []
        for bundle in self.bundles.values():
            summaries.append(
                BundleSummary(
                    id=bundle.id,
                    file_count=bundle.file_count,
                    total_size=bundle.total_size,
                    created_at=bundle.created_at,
                )
            )
        return sorted(summaries, key=lambda b: b.created_at, reverse=True)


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
