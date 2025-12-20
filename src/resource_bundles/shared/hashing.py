import hashlib
from pathlib import Path

from resource_bundles.shared.constants import CHUNK_SIZE


def compute_hash(file_path: Path, chunk_size: int = CHUNK_SIZE) -> tuple[str, int]:
    hasher = hashlib.sha256()
    size = 0

    with open(file_path, "rb") as f:
        while chunk := f.read(chunk_size):
            hasher.update(chunk)
            size += len(chunk)

    return hasher.hexdigest(), size


def verify_hash(content: bytes, expected_hash: str) -> bool:
    actual_hash = hashlib.sha256(content).hexdigest()
    return actual_hash == expected_hash
