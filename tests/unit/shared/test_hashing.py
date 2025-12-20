import hashlib
from pathlib import Path

import pytest

from resource_bundles.shared.hashing import compute_hash, verify_hash


class TestComputeHash:
    def test_compute_hash_small_file(self, tmp_path: Path):
        content = b"Hello, World!"
        file_path = tmp_path / "test.txt"
        file_path.write_bytes(content)

        hash_value, size = compute_hash(file_path)

        expected_hash = hashlib.sha256(content).hexdigest()
        assert hash_value == expected_hash
        assert size == len(content)

    def test_compute_hash_empty_file(self, tmp_path: Path):
        file_path = tmp_path / "empty.txt"
        file_path.write_bytes(b"")

        hash_value, size = compute_hash(file_path)

        expected_hash = hashlib.sha256(b"").hexdigest()
        assert hash_value == expected_hash
        assert size == 0

    def test_compute_hash_large_file(self, tmp_path: Path):
        content = b"x" * (8192 * 3 + 100)
        file_path = tmp_path / "large.bin"
        file_path.write_bytes(content)

        hash_value, size = compute_hash(file_path)

        expected_hash = hashlib.sha256(content).hexdigest()
        assert hash_value == expected_hash
        assert size == len(content)

    def test_compute_hash_binary_file(self, tmp_path: Path):
        content = bytes(range(256))
        file_path = tmp_path / "binary.bin"
        file_path.write_bytes(content)

        hash_value, size = compute_hash(file_path)

        expected_hash = hashlib.sha256(content).hexdigest()
        assert hash_value == expected_hash
        assert size == 256

    def test_compute_hash_nonexistent_file(self, tmp_path: Path):
        file_path = tmp_path / "nonexistent.txt"

        with pytest.raises(FileNotFoundError):
            compute_hash(file_path)

    def test_compute_hash_custom_chunk_size(self, tmp_path: Path):
        content = b"Test content for custom chunk size"
        file_path = tmp_path / "test.txt"
        file_path.write_bytes(content)

        hash1, _ = compute_hash(file_path, chunk_size=4)
        hash2, _ = compute_hash(file_path, chunk_size=1024)

        assert hash1 == hash2


class TestVerifyHash:
    def test_verify_matching_hash(self):
        content = b"Test content"
        expected_hash = hashlib.sha256(content).hexdigest()

        assert verify_hash(content, expected_hash) is True

    def test_verify_mismatched_hash(self):
        content = b"Test content"
        wrong_hash = "a" * 64

        assert verify_hash(content, wrong_hash) is False

    def test_verify_empty_content(self):
        content = b""
        expected_hash = hashlib.sha256(content).hexdigest()

        assert verify_hash(content, expected_hash) is True
