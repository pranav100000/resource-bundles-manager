from pathlib import Path

from fastapi.testclient import TestClient


class TestBlobEndpoints:
    def test_check_blobs_empty(self, test_client: TestClient):
        response = test_client.post(
            "/blobs/check",
            json={"hashes": ["a" * 64, "b" * 64]},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["existing"] == {"a" * 64: False, "b" * 64: False}
        assert set(data["missing"]) == {"a" * 64, "b" * 64}

    def test_upload_blob(self, test_client: TestClient, sample_file):
        path, expected_hash, size = sample_file

        with open(path, "rb") as f:
            response = test_client.post(
                f"/blobs/{expected_hash}",
                files={"file": ("test.txt", f, "application/octet-stream")},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "uploaded"
        assert data["hash"] == expected_hash
        assert data["size"] == size

    def test_upload_and_check(self, test_client: TestClient, sample_file):
        path, expected_hash, _ = sample_file

        with open(path, "rb") as f:
            response = test_client.post(
                f"/blobs/{expected_hash}",
                files={"file": ("test.txt", f, "application/octet-stream")},
            )
        assert response.status_code == 200

        response = test_client.post(
            "/blobs/check",
            json={"hashes": [expected_hash]},
        )

        assert response.json()["existing"][expected_hash] is True
        assert response.json()["missing"] == []

    def test_upload_existing_blob(self, test_client: TestClient, sample_file):
        path, expected_hash, _ = sample_file

        with open(path, "rb") as f:
            test_client.post(
                f"/blobs/{expected_hash}",
                files={"file": ("test.txt", f, "application/octet-stream")},
            )

        with open(path, "rb") as f:
            response = test_client.post(
                f"/blobs/{expected_hash}",
                files={"file": ("test.txt", f, "application/octet-stream")},
            )

        assert response.status_code == 200
        assert response.json()["status"] == "exists"

    def test_upload_hash_mismatch(self, test_client: TestClient, tmp_path: Path):
        content = b"actual content"
        file_path = tmp_path / "file.txt"
        file_path.write_bytes(content)

        wrong_hash = "0" * 64

        with open(file_path, "rb") as f:
            response = test_client.post(
                f"/blobs/{wrong_hash}",
                files={"file": ("test.txt", f, "application/octet-stream")},
            )

        assert response.status_code == 400
        assert response.json()["code"] == "HASH_MISMATCH"

    def test_upload_invalid_hash_format(self, test_client: TestClient, sample_file):
        path, _, _ = sample_file

        with open(path, "rb") as f:
            response = test_client.post(
                "/blobs/invalid-hash",
                files={"file": ("test.txt", f, "application/octet-stream")},
            )

        assert response.status_code == 422

    def test_check_invalid_hash_format(self, test_client: TestClient):
        response = test_client.post(
            "/blobs/check",
            json={"hashes": ["invalid"]},
        )

        assert response.status_code == 422
