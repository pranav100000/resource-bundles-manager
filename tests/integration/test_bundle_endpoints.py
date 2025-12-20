import hashlib
import tarfile
from io import BytesIO

from fastapi.testclient import TestClient


class TestBundleEndpoints:
    def _upload_file(self, client: TestClient, content: bytes) -> tuple[str, int]:
        hash_value = hashlib.sha256(content).hexdigest()
        client.post(
            f"/blobs/{hash_value}",
            files={"file": ("file.bin", BytesIO(content), "application/octet-stream")},
        )
        return hash_value, len(content)

    def test_create_bundle(self, test_client: TestClient):
        hash1, size1 = self._upload_file(test_client, b"content1")
        hash2, size2 = self._upload_file(test_client, b"content2")

        response = test_client.post(
            "/bundles",
            json={
                "files": [
                    {"path": "file1.txt", "hash": hash1, "size": size1},
                    {"path": "file2.txt", "hash": hash2, "size": size2},
                ]
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert len(data["id"]) == 12
        assert data["file_count"] == 2
        assert data["total_size"] == size1 + size2

    def test_create_bundle_missing_blob(self, test_client: TestClient):
        response = test_client.post(
            "/bundles",
            json={
                "files": [
                    {"path": "file.txt", "hash": "a" * 64, "size": 100},
                ]
            },
        )

        assert response.status_code == 400
        assert response.json()["code"] == "MISSING_BLOBS"

    def test_list_bundles_empty(self, test_client: TestClient):
        response = test_client.get("/bundles")

        assert response.status_code == 200
        assert response.json()["bundles"] == []

    def test_list_bundles(self, test_client: TestClient):
        hash1, size1 = self._upload_file(test_client, b"content")
        test_client.post(
            "/bundles",
            json={
                "files": [
                    {"path": "file.txt", "hash": hash1, "size": size1},
                ]
            },
        )

        response = test_client.get("/bundles")

        assert response.status_code == 200
        bundles = response.json()["bundles"]
        assert len(bundles) == 1
        assert bundles[0]["file_count"] == 1

    def test_get_bundle(self, test_client: TestClient):
        hash1, size1 = self._upload_file(test_client, b"content")
        create_response = test_client.post(
            "/bundles",
            json={
                "files": [
                    {"path": "file.txt", "hash": hash1, "size": size1},
                ]
            },
        )
        bundle_id = create_response.json()["id"]

        response = test_client.get(f"/bundles/{bundle_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == bundle_id
        assert len(data["files"]) == 1
        assert data["files"][0]["path"] == "file.txt"

    def test_get_bundle_not_found(self, test_client: TestClient):
        response = test_client.get("/bundles/000000000000")

        assert response.status_code == 404
        assert response.json()["code"] == "BUNDLE_NOT_FOUND"

    def test_download_bundle(self, test_client: TestClient):
        content1 = b"file 1 content"
        content2 = b"file 2 content"
        hash1, size1 = self._upload_file(test_client, content1)
        hash2, size2 = self._upload_file(test_client, content2)

        create_response = test_client.post(
            "/bundles",
            json={
                "files": [
                    {"path": "file1.txt", "hash": hash1, "size": size1},
                    {"path": "dir/file2.txt", "hash": hash2, "size": size2},
                ]
            },
        )
        bundle_id = create_response.json()["id"]

        response = test_client.get(f"/bundles/{bundle_id}/download")

        assert response.status_code == 200
        assert response.headers["content-type"] == "application/gzip"
        assert f"bundle_{bundle_id}.tar.gz" in response.headers["content-disposition"]

        archive = tarfile.open(fileobj=BytesIO(response.content), mode="r:gz")
        names = archive.getnames()
        assert "file1.txt" in names
        assert "dir/file2.txt" in names

        f1 = archive.extractfile("file1.txt")
        assert f1.read() == content1

        f2 = archive.extractfile("dir/file2.txt")
        assert f2.read() == content2

    def test_download_bundle_not_found(self, test_client: TestClient):
        response = test_client.get("/bundles/000000000000/download")

        assert response.status_code == 404
