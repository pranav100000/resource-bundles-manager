"""Pydantic models for API requests and responses."""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator

from resource_bundles.shared.constants import (
    BUNDLE_ID_LENGTH,
    HASH_LENGTH,
    MAX_HASHES_PER_REQUEST,
    MAX_PATH_LENGTH,
    is_valid_hash,
)


# =============================================================================
# File and Bundle Models
# =============================================================================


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


# =============================================================================
# Blob Models
# =============================================================================


class BlobStatus(str, Enum):
    """Status of a blob upload operation."""

    UPLOADED = "uploaded"
    EXISTS = "exists"


class BlobCheckRequest(BaseModel):
    """Request to check existence of multiple blobs."""

    hashes: list[str] = Field(..., min_length=1, max_length=MAX_HASHES_PER_REQUEST)

    @field_validator("hashes")
    @classmethod
    def validate_hashes(cls, v: list[str]) -> list[str]:
        for h in v:
            if not is_valid_hash(h):
                raise ValueError(f"Invalid hash format: {h}")
        return v


class BlobCheckResponse(BaseModel):
    """Response indicating which blobs exist."""

    existing: dict[str, bool]
    missing: list[str]


class BlobUploadResponse(BaseModel):
    """Response after uploading a blob."""

    status: BlobStatus
    hash: str
    size: int | None = None


# =============================================================================
# Bundle Request/Response Models
# =============================================================================


class CreateBundleRequest(BaseModel):
    """Request to create a new bundle."""

    files: list[FileEntry] = Field(..., min_length=1)


class CreateBundleResponse(BaseModel):
    """Response after creating a bundle."""

    id: str
    file_count: int
    total_size: int
    created_at: datetime


class BundleListResponse(BaseModel):
    """Response containing a list of bundles."""

    bundles: list[BundleSummary]


# =============================================================================
# Error Models
# =============================================================================


class ErrorResponse(BaseModel):
    """Standard error response format."""

    detail: str
    code: str | None = None
    context: dict[str, Any] | None = None
