import subprocess
import tarfile
import tempfile
import time
from pathlib import Path

import httpx
import pytest


@pytest.fixture(scope="module")
def server_process():
    with tempfile.TemporaryDirectory() as storage_dir:
        process = subprocess.Popen(
            [
                "uv",
                "run",
                "uvicorn",
                "resource_bundles.server.main:app",
                "--port",
                "8765",
            ],
            env={
                **dict(__import__("os").environ),
                "STORAGE_PATH": storage_dir,
            },
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        for _ in range(10):
            try:
                response = httpx.get("http://localhost:8765/bundles", timeout=1)
                if response.status_code == 200:
                    break
            except httpx.ConnectError:
                time.sleep(0.2)
        else:
            process.kill()
            pytest.fail("Server failed to start")

        yield "http://localhost:8765"

        process.terminate()
        process.wait(timeout=5)


@pytest.fixture
def test_files(tmp_path: Path) -> Path:
    test_dir = tmp_path / "test_bundle"
    test_dir.mkdir()

    (test_dir / "config.yaml").write_text("key: value\nname: test")
    (test_dir / "data.txt").write_text("Hello, World!")

    models_dir = test_dir / "models"
    models_dir.mkdir()
    (models_dir / "weights.bin").write_bytes(b"fake model weights" * 100)

    return test_dir


class TestFullWorkflow:
    def test_create_list_info_download(
        self, server_process: str, test_files: Path, tmp_path: Path
    ):
        server_url = server_process

        result = subprocess.run(
            ["uv", "run", "bundle", "create", str(test_files), "--server", server_url],
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, f"Create failed: {result.stderr}"
        assert "Bundle created successfully" in result.stdout

        bundle_id = None
        for line in result.stdout.split("\n"):
            if "Bundle ID:" in line:
                bundle_id = line.split(":")[-1].strip()
                break
        assert bundle_id is not None, "Could not find bundle ID in output"
        assert len(bundle_id) == 12

        result = subprocess.run(
            ["uv", "run", "bundle", "list", "--server", server_url],
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, f"List failed: {result.stderr}"
        assert bundle_id in result.stdout

        result = subprocess.run(
            ["uv", "run", "bundle", "info", bundle_id, "--server", server_url],
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, f"Info failed: {result.stderr}"
        assert bundle_id in result.stdout
        assert "config.yaml" in result.stdout
        assert "models/weights.bin" in result.stdout

        download_dir = tmp_path / "downloads"
        download_dir.mkdir()

        result = subprocess.run(
            [
                "uv",
                "run",
                "bundle",
                "download",
                bundle_id,
                "-o",
                str(download_dir),
                "--server",
                server_url,
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, f"Download failed: {result.stderr}"

        archive_path = download_dir / f"bundle_{bundle_id}.tar.gz"
        assert archive_path.exists()

        with tarfile.open(archive_path, "r:gz") as tar:
            names = tar.getnames()
            assert "test_bundle/config.yaml" in names
            assert "test_bundle/data.txt" in names
            assert "test_bundle/models/weights.bin" in names

            config_file = tar.extractfile("test_bundle/config.yaml")
            assert config_file is not None
            assert b"key: value" in config_file.read()

    def test_deduplication(self, server_process: str, tmp_path: Path):
        server_url = server_process

        shared_content = b"This is shared content that appears in both bundles" * 100

        bundle1_dir = tmp_path / "bundle1"
        bundle1_dir.mkdir()
        (bundle1_dir / "shared.bin").write_bytes(shared_content)
        (bundle1_dir / "unique1.txt").write_text("unique to bundle 1")

        result1 = subprocess.run(
            ["uv", "run", "bundle", "create", str(bundle1_dir), "--server", server_url],
            capture_output=True,
            text=True,
            check=False,
        )
        assert result1.returncode == 0

        bundle2_dir = tmp_path / "bundle2"
        bundle2_dir.mkdir()
        (bundle2_dir / "shared.bin").write_bytes(shared_content)
        (bundle2_dir / "unique2.txt").write_text("unique to bundle 2")

        result2 = subprocess.run(
            ["uv", "run", "bundle", "create", str(bundle2_dir), "--server", server_url],
            capture_output=True,
            text=True,
            check=False,
        )
        assert result2.returncode == 0
        assert "Skipping" in result2.stdout or "already uploaded" in result2.stdout

    def test_bundle_not_found(self, server_process: str):
        server_url = server_process

        result = subprocess.run(
            ["uv", "run", "bundle", "info", "000000000000", "--server", server_url],
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 1
        assert "not found" in result.stdout.lower() or "error" in result.stdout.lower()

    def test_empty_directory(self, server_process: str, tmp_path: Path):
        server_url = server_process

        empty_dir = tmp_path / "empty"
        empty_dir.mkdir()

        result = subprocess.run(
            ["uv", "run", "bundle", "create", str(empty_dir), "--server", server_url],
            capture_output=True,
            text=True,
            check=False,
        )
        assert "No files found" in result.stdout or result.returncode == 0
