"""File collection utilities for creating bundles."""

from dataclasses import dataclass
from pathlib import Path

import structlog

from resource_bundles.shared.constants import CHUNK_SIZE
from resource_bundles.shared.hashing import compute_hash
from resource_bundles.shared.models import FileEntry

logger = structlog.get_logger()


@dataclass
class CollectedFile:
    """A file collected for bundling with its metadata."""

    absolute_path: Path
    relative_path: str
    hash: str
    size: int


class FileCollector:
    """Collects files from paths and computes their hashes."""

    def __init__(self, chunk_size: int = CHUNK_SIZE):
        self.chunk_size = chunk_size

    def _collect_file(self, file_path: Path, relative_path: str) -> CollectedFile:
        """Collect a single file with its hash and metadata."""
        hash_value, size = compute_hash(file_path, self.chunk_size)
        return CollectedFile(
            absolute_path=file_path,
            relative_path=relative_path,
            hash=hash_value,
            size=size,
        )

    def collect(self, paths: list[Path]) -> list[CollectedFile]:
        """Collect all files from the given paths (files or directories)."""
        collected: list[CollectedFile] = []

        for path in paths:
            path = path.resolve()

            if path.is_file():
                collected.append(self._collect_file(path, path.name))
            elif path.is_dir():
                for file_path in path.rglob("*"):
                    if file_path.is_file():
                        relative = str(file_path.relative_to(path.parent))
                        collected.append(self._collect_file(file_path, relative))
            else:
                logger.warning(
                    "path.skipped",
                    path=str(path),
                    reason="not file or directory",
                )

        return collected

    @staticmethod
    def to_file_entries(collected: list[CollectedFile]) -> list[FileEntry]:
        """Convert collected files to FileEntry models."""
        return [
            FileEntry(path=f.relative_path, hash=f.hash, size=f.size) for f in collected
        ]
