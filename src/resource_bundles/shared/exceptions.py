from typing import Any


class ResourceBundleError(Exception):
    def __init__(
        self,
        message: str,
        code: str | None = None,
        context: dict[str, Any] | None = None,
    ):
        super().__init__(message)
        self.code = code
        self.context = context or {}


class StorageError(ResourceBundleError):
    pass


class BlobNotFoundError(StorageError):
    def __init__(self, hash_value: str):
        super().__init__(
            f"Blob not found: {hash_value}",
            code="BLOB_NOT_FOUND",
            context={"hash": hash_value},
        )
        self.hash = hash_value


class BundleNotFoundError(StorageError):
    def __init__(self, bundle_id: str):
        super().__init__(
            f"Bundle not found: {bundle_id}",
            code="BUNDLE_NOT_FOUND",
            context={"bundle_id": bundle_id},
        )
        self.bundle_id = bundle_id


class HashMismatchError(StorageError):
    def __init__(self, expected: str, actual: str):
        super().__init__(
            f"Hash mismatch: expected {expected}, got {actual}",
            code="HASH_MISMATCH",
            context={"expected": expected, "actual": actual},
        )
        self.expected = expected
        self.actual = actual


class MissingBlobsError(StorageError):
    def __init__(self, missing: list[tuple[str, str]]):
        super().__init__(
            "Missing blobs for bundle creation",
            code="MISSING_BLOBS",
            context={"missing": [{"hash": h, "path": p} for h, p in missing]},
        )
        self.missing = missing


class ClientError(ResourceBundleError):
    pass


class ServerConnectionError(ClientError):
    def __init__(self, message: str = "Cannot connect to server"):
        super().__init__(message, code="CONNECTION_ERROR")


class ServerResponseError(ClientError):
    def __init__(self, status_code: int, detail: str):
        super().__init__(
            f"Server error ({status_code}): {detail}",
            code="SERVER_ERROR",
            context={"status_code": status_code, "detail": detail},
        )
        self.status_code = status_code
        self.detail = detail
