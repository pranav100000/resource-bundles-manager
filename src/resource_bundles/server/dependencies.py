from functools import lru_cache
from typing import Annotated

from fastapi import Depends

from resource_bundles.server.config import Settings
from resource_bundles.server.services.blob_service import BlobService
from resource_bundles.server.services.bundle_service import BundleService
from resource_bundles.server.storage.base import StorageBackend
from resource_bundles.server.storage.filesystem import LocalFilesystemStorage


@lru_cache
def get_settings() -> Settings:
    return Settings()


def get_storage(settings: Annotated[Settings, Depends(get_settings)]) -> StorageBackend:
    return LocalFilesystemStorage(settings.storage_path)


def get_blob_service(
    storage: Annotated[StorageBackend, Depends(get_storage)],
) -> BlobService:
    return BlobService(storage)


def get_bundle_service(
    storage: Annotated[StorageBackend, Depends(get_storage)],
) -> BundleService:
    return BundleService(storage)
