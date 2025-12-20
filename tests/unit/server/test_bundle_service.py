import pytest

from resource_bundles.server.services.bundle_service import BundleService
from resource_bundles.shared.exceptions import MissingBlobsError
from resource_bundles.shared.models import CreateBundleRequest, FileEntry
from tests.conftest import InMemoryStorage


class TestBundleService:
    def test_create_bundle_success(self, memory_storage: InMemoryStorage):
        memory_storage.blobs["a" * 64] = b"content1"
        memory_storage.blobs["b" * 64] = b"content2"

        service = BundleService(memory_storage)
        request = CreateBundleRequest(
            files=[
                FileEntry(path="file1.txt", hash="a" * 64, size=8),
                FileEntry(path="file2.txt", hash="b" * 64, size=8),
            ]
        )

        result = service.create(request)

        assert len(result.id) == 12
        assert result.file_count == 2
        assert result.total_size == 16
        assert result.id in memory_storage.bundles

    def test_create_bundle_missing_blobs(self, memory_storage: InMemoryStorage):
        memory_storage.blobs["a" * 64] = b"content1"

        service = BundleService(memory_storage)
        request = CreateBundleRequest(
            files=[
                FileEntry(path="file1.txt", hash="a" * 64, size=8),
                FileEntry(path="file2.txt", hash="b" * 64, size=8),
            ]
        )

        with pytest.raises(MissingBlobsError) as exc_info:
            service.create(request)

        assert ("b" * 64, "file2.txt") in exc_info.value.missing

    def test_get_bundle_success(self, memory_storage: InMemoryStorage, sample_bundle):
        memory_storage.bundles[sample_bundle.id] = sample_bundle

        service = BundleService(memory_storage)
        result = service.get(sample_bundle.id)

        assert result.id == sample_bundle.id
        assert result.file_count == sample_bundle.file_count

    def test_list_bundles_empty(self, memory_storage: InMemoryStorage):
        service = BundleService(memory_storage)
        result = service.list_all()

        assert result == []

    def test_list_bundles_sorted_by_date(
        self, memory_storage: InMemoryStorage, sample_bundle
    ):
        from datetime import datetime, timedelta, timezone

        older_bundle = sample_bundle.model_copy(
            update={
                "id": "111111111111",
                "created_at": datetime.now(timezone.utc) - timedelta(days=1),
            }
        )
        newer_bundle = sample_bundle.model_copy(
            update={
                "id": "222222222222",
                "created_at": datetime.now(timezone.utc),
            }
        )

        memory_storage.bundles[older_bundle.id] = older_bundle
        memory_storage.bundles[newer_bundle.id] = newer_bundle

        service = BundleService(memory_storage)
        result = service.list_all()

        assert len(result) == 2
        assert result[0].id == newer_bundle.id
        assert result[1].id == older_bundle.id
