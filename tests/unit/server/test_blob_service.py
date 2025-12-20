import hashlib
import io

import pytest

from resource_bundles.server.services.blob_service import BlobService
from resource_bundles.shared.exceptions import HashMismatchError
from resource_bundles.shared.models import BlobCheckRequest
from tests.conftest import InMemoryStorage


class TestBlobService:
    def test_check_existence_empty_storage(self, memory_storage: InMemoryStorage):
        service = BlobService(memory_storage)

        request = BlobCheckRequest(hashes=["a" * 64, "b" * 64])
        result = service.check_existence(request)

        assert result.existing == {"a" * 64: False, "b" * 64: False}
        assert set(result.missing) == {"a" * 64, "b" * 64}

    def test_check_existence_all_present(self, memory_storage: InMemoryStorage):
        memory_storage.blobs["a" * 64] = b"content1"
        memory_storage.blobs["b" * 64] = b"content2"
        service = BlobService(memory_storage)

        request = BlobCheckRequest(hashes=["a" * 64, "b" * 64])
        result = service.check_existence(request)

        assert result.existing == {"a" * 64: True, "b" * 64: True}
        assert result.missing == []

    def test_check_existence_partial(self, memory_storage: InMemoryStorage):
        memory_storage.blobs["a" * 64] = b"content"
        service = BlobService(memory_storage)

        request = BlobCheckRequest(hashes=["a" * 64, "b" * 64])
        result = service.check_existence(request)

        assert result.existing["a" * 64] is True
        assert result.existing["b" * 64] is False
        assert result.missing == ["b" * 64]

    def test_upload_new_blob(self, memory_storage: InMemoryStorage):
        service = BlobService(memory_storage)
        content = b"test content"
        hash_value = hashlib.sha256(content).hexdigest()

        result = service.upload(hash_value, io.BytesIO(content))

        assert result.status == "uploaded"
        assert result.hash == hash_value
        assert result.size == len(content)
        assert memory_storage.blobs[hash_value] == content

    def test_upload_existing_blob(self, memory_storage: InMemoryStorage):
        content = b"test content"
        hash_value = hashlib.sha256(content).hexdigest()
        memory_storage.blobs[hash_value] = content

        service = BlobService(memory_storage)
        result = service.upload(hash_value, io.BytesIO(content))

        assert result.status == "exists"
        assert result.hash == hash_value
        assert result.size is None

    def test_upload_hash_mismatch(self, memory_storage: InMemoryStorage):
        service = BlobService(memory_storage)
        content = b"actual content"
        wrong_hash = "0" * 64

        with pytest.raises(HashMismatchError) as exc_info:
            service.upload(wrong_hash, io.BytesIO(content))

        assert exc_info.value.expected == wrong_hash
        assert wrong_hash not in memory_storage.blobs
