from typing import BinaryIO

from resource_bundles.server.storage.base import StorageBackend
from resource_bundles.shared.models import (
    BlobCheckRequest,
    BlobCheckResponse,
    BlobStatus,
    BlobUploadResponse,
)


class BlobService:
    def __init__(self, storage: StorageBackend):
        self._storage = storage

    def check_existence(self, request: BlobCheckRequest) -> BlobCheckResponse:
        existing = self._storage.check_blobs(request.hashes)
        missing = [h for h, exists in existing.items() if not exists]
        return BlobCheckResponse(existing=existing, missing=missing)

    def upload(self, hash_value: str, content: BinaryIO) -> BlobUploadResponse:
        if self._storage.blob_exists(hash_value):
            return BlobUploadResponse(status=BlobStatus.EXISTS, hash=hash_value)

        size = self._storage.store_blob(hash_value, content)
        return BlobUploadResponse(
            status=BlobStatus.UPLOADED, hash=hash_value, size=size
        )
