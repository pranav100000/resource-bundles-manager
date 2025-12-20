from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator

from resource_bundles.shared.constants import (
    HASH_LENGTH,
    BUNDLE_ID_LENGTH,
    MAX_PATH_LENGTH,
    MAX_HASHES_PER_REQUEST,
    is_valid_hash,
)


class FileEntry(BaseModel):
    path: str = Field(..., min_length=1, max_length=MAX_PATH_LENGTH)
    hash: str = Field(..., pattern=rf"^[a-f0-9]{{{HASH_LENGTH}}}$")
    size: int = Field(..., ge=0)

    @field_validator("path")
    @classmethod
    def validate_path_safety(cls, v: str) -> str:
        if ".." in v:
            raise ValueError("Invalid path: contains '..' (path traversal attempt)")
        if v.startswith("/") or v.startswith("\\"):
            raise ValueError("Invalid path: absolute paths not allowed")
        if any(ord(c) < 32 for c in v):
            raise ValueError("Invalid path: contains control characters")
        return v


class BundleSummary(BaseModel):
    id: str = Field(..., pattern=rf"^[a-f0-9]{{{BUNDLE_ID_LENGTH}}}$")
    file_count: int = Field(..., ge=0)
    total_size: int = Field(..., ge=0)
    created_at: datetime


class Bundle(BundleSummary):
    files: list[FileEntry]


class BlobCheckRequest(BaseModel):
    hashes: list[str] = Field(..., min_length=1, max_length=MAX_HASHES_PER_REQUEST)

    @field_validator("hashes")
    @classmethod
    def validate_hashes(cls, v: list[str]) -> list[str]:
        for h in v:
            if not is_valid_hash(h):
                raise ValueError(f"Invalid hash format: {h}")
        return v


class BlobCheckResponse(BaseModel):
    existing: dict[str, bool]
    missing: list[str]


class BlobStatus(str, Enum):
    UPLOADED = "uploaded"
    EXISTS = "exists"


class BlobUploadResponse(BaseModel):
    status: BlobStatus
    hash: str
    size: int | None = None


class CreateBundleRequest(BaseModel):
    files: list[FileEntry] = Field(..., min_length=1)


class CreateBundleResponse(BaseModel):
    id: str
    file_count: int
    total_size: int
    created_at: datetime


class BundleListResponse(BaseModel):
    bundles: list[BundleSummary]


class ErrorResponse(BaseModel):
    detail: str
    code: str | None = None
    context: dict[str, Any] | None = None
