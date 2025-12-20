from dataclasses import dataclass
from pathlib import Path

import structlog

from resource_bundles.shared.constants import CHUNK_SIZE
from resource_bundles.shared.hashing import compute_hash
from resource_bundles.shared.models import FileEntry

logger = structlog.get_logger()


@dataclass
class CollectedFile:
    absolute_path: Path
    relative_path: str
    hash: str
    size: int


class FileCollector:
    def __init__(self, chunk_size: int = CHUNK_SIZE):
        self.chunk_size = chunk_size

    def collect(self, paths: list[Path]) -> list[CollectedFile]:
        collected: list[CollectedFile] = []

        for path in paths:
            path = path.resolve()

            if path.is_file():
                hash_value, size = compute_hash(path, self.chunk_size)
                collected.append(
                    CollectedFile(
                        absolute_path=path,
                        relative_path=path.name,
                        hash=hash_value,
                        size=size,
                    )
                )
            elif path.is_dir():
                for file_path in path.rglob("*"):
                    if file_path.is_file():
                        relative = str(file_path.relative_to(path.parent))
                        hash_value, size = compute_hash(file_path, self.chunk_size)
                        collected.append(
                            CollectedFile(
                                absolute_path=file_path,
                                relative_path=relative,
                                hash=hash_value,
                                size=size,
                            )
                        )
            else:
                logger.warning(
                    "path.skipped",
                    path=str(path),
                    reason="not file or directory",
                )

        return collected

    def to_file_entries(self, collected: list[CollectedFile]) -> list[FileEntry]:
        return [
            FileEntry(path=f.relative_path, hash=f.hash, size=f.size) for f in collected
        ]
