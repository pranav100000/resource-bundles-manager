import pytest
from pydantic import ValidationError

from resource_bundles.shared.models import (
    BlobCheckRequest,
    FileEntry,
)


class TestFileEntry:
    def test_valid_file_entry(self):
        entry = FileEntry(
            path="config.yaml",
            hash="a" * 64,
            size=1024,
        )
        assert entry.path == "config.yaml"
        assert entry.size == 1024

    def test_nested_path(self):
        entry = FileEntry(
            path="models/weights/layer1.bin",
            hash="b" * 64,
            size=2048,
        )
        assert entry.path == "models/weights/layer1.bin"

    def test_path_traversal_rejected(self):
        with pytest.raises(ValidationError) as exc_info:
            FileEntry(
                path="../../../etc/passwd",
                hash="a" * 64,
                size=100,
            )
        assert "traversal" in str(exc_info.value).lower()

    def test_absolute_path_rejected(self):
        with pytest.raises(ValidationError) as exc_info:
            FileEntry(
                path="/etc/passwd",
                hash="a" * 64,
                size=100,
            )
        assert "absolute" in str(exc_info.value).lower()

    def test_backslash_absolute_path_rejected(self):
        with pytest.raises(ValidationError) as exc_info:
            FileEntry(
                path="\\Windows\\System32\\config",
                hash="a" * 64,
                size=100,
            )
        assert "absolute" in str(exc_info.value).lower()

    def test_control_characters_rejected(self):
        with pytest.raises(ValidationError) as exc_info:
            FileEntry(
                path="file\x00name.txt",
                hash="a" * 64,
                size=100,
            )
        assert "control" in str(exc_info.value).lower()

    def test_invalid_hash_format(self):
        with pytest.raises(ValidationError):
            FileEntry(
                path="test.txt",
                hash="invalid-hash",
                size=100,
            )

    def test_hash_must_be_64_chars(self):
        with pytest.raises(ValidationError):
            FileEntry(
                path="test.txt",
                hash="a" * 63,
                size=100,
            )

    def test_negative_size_rejected(self):
        with pytest.raises(ValidationError):
            FileEntry(
                path="test.txt",
                hash="a" * 64,
                size=-1,
            )


class TestBlobCheckRequest:
    def test_valid_request(self):
        request = BlobCheckRequest(
            hashes=["a" * 64, "b" * 64],
        )
        assert len(request.hashes) == 2

    def test_empty_hashes_rejected(self):
        with pytest.raises(ValidationError):
            BlobCheckRequest(hashes=[])

    def test_invalid_hash_in_list_rejected(self):
        with pytest.raises(ValidationError):
            BlobCheckRequest(
                hashes=["a" * 64, "invalid"],
            )

    def test_max_hashes_limit(self):
        with pytest.raises(ValidationError):
            BlobCheckRequest(
                hashes=["a" * 64] * 1001,
            )

    def test_at_max_hashes_allowed(self):
        request = BlobCheckRequest(
            hashes=[f"{i:064x}" for i in range(1000)],
        )
        assert len(request.hashes) == 1000
