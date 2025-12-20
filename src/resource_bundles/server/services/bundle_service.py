from datetime import datetime, timezone
from uuid import uuid4

from resource_bundles.server.storage.base import StorageBackend
from resource_bundles.shared.constants import BUNDLE_ID_LENGTH
from resource_bundles.shared.models import (
    Bundle,
    BundleSummary,
    CreateBundleRequest,
    CreateBundleResponse,
)


class BundleService:
    def __init__(self, storage: StorageBackend):
        self._storage = storage

    def create(self, request: CreateBundleRequest) -> CreateBundleResponse:
        bundle_id = uuid4().hex[:BUNDLE_ID_LENGTH]
        total_size = sum(f.size for f in request.files)

        bundle = Bundle(
            id=bundle_id,
            files=request.files,
            file_count=len(request.files),
            total_size=total_size,
            created_at=datetime.now(timezone.utc),
        )

        self._storage.store_bundle(bundle)

        return CreateBundleResponse(
            id=bundle.id,
            file_count=bundle.file_count,
            total_size=bundle.total_size,
            created_at=bundle.created_at,
        )

    def get(self, bundle_id: str) -> Bundle:
        return self._storage.get_bundle(bundle_id)

    def list_all(self) -> list[BundleSummary]:
        return self._storage.list_bundles()
