import asyncio
from pathlib import Path
from typing import Any, Callable

import httpx

from resource_bundles.shared.constants import CHUNK_SIZE
from resource_bundles.shared.exceptions import (
    ServerConnectionError,
    ServerResponseError,
)
from resource_bundles.shared.models import (
    BlobCheckRequest,
    BlobCheckResponse,
    BlobUploadResponse,
    Bundle,
    BundleListResponse,
    CreateBundleRequest,
    CreateBundleResponse,
)


class BundleClient:
    def __init__(self, base_url: str, timeout: float = 30.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self) -> "BundleClient":
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=httpx.Timeout(self.timeout, connect=10.0),
        )
        return self

    async def __aexit__(self, *args: Any) -> None:
        if self._client:
            await self._client.aclose()

    def _handle_response(self, response: httpx.Response) -> None:
        if response.status_code >= 400:
            try:
                detail = response.json().get("detail", response.text)
            except (ValueError, KeyError):
                detail = response.text
            raise ServerResponseError(response.status_code, detail)

    async def check_blobs(self, hashes: list[str]) -> BlobCheckResponse:
        try:
            response = await self._client.post(
                "/blobs/check",
                json=BlobCheckRequest(hashes=hashes).model_dump(),
            )
            self._handle_response(response)
            return BlobCheckResponse.model_validate(response.json())
        except httpx.ConnectError as e:
            raise ServerConnectionError(f"Cannot connect to server: {e}") from e

    async def upload_blob(self, hash_value: str, file_path: Path) -> BlobUploadResponse:
        try:
            with open(file_path, "rb") as f:
                response = await self._client.post(
                    f"/blobs/{hash_value}",
                    files={"file": (file_path.name, f, "application/octet-stream")},
                )
            self._handle_response(response)
            return BlobUploadResponse.model_validate(response.json())
        except httpx.ConnectError as e:
            raise ServerConnectionError(f"Cannot connect to server: {e}") from e

    async def upload_blobs_parallel(
        self,
        uploads: list[tuple[str, Path]],
        max_concurrent: int = 5,
        progress_callback: Callable[[str, Path], None] | None = None,
    ) -> list[BlobUploadResponse]:
        semaphore = asyncio.Semaphore(max_concurrent)

        async def upload_with_semaphore(
            hash_value: str, path: Path
        ) -> BlobUploadResponse:
            async with semaphore:
                result = await self.upload_blob(hash_value, path)
                if progress_callback:
                    progress_callback(hash_value, path)
                return result

        tasks = [upload_with_semaphore(h, p) for h, p in uploads]
        return await asyncio.gather(*tasks)

    async def create_bundle(self, request: CreateBundleRequest) -> CreateBundleResponse:
        try:
            response = await self._client.post(
                "/bundles",
                json=request.model_dump(),
            )
            self._handle_response(response)
            return CreateBundleResponse.model_validate(response.json())
        except httpx.ConnectError as e:
            raise ServerConnectionError(f"Cannot connect to server: {e}") from e

    async def list_bundles(self) -> BundleListResponse:
        try:
            response = await self._client.get("/bundles")
            self._handle_response(response)
            return BundleListResponse.model_validate(response.json())
        except httpx.ConnectError as e:
            raise ServerConnectionError(f"Cannot connect to server: {e}") from e

    async def get_bundle(self, bundle_id: str) -> Bundle:
        try:
            response = await self._client.get(f"/bundles/{bundle_id}")
            self._handle_response(response)
            return Bundle.model_validate(response.json())
        except httpx.ConnectError as e:
            raise ServerConnectionError(f"Cannot connect to server: {e}") from e

    async def download_bundle(
        self,
        bundle_id: str,
        output_path: Path,
        progress_callback: Callable[[int], None] | None = None,
    ) -> Path:
        try:
            async with self._client.stream(
                "GET", f"/bundles/{bundle_id}/download"
            ) as response:
                self._handle_response(response)

                filename = f"bundle_{bundle_id}.tar.gz"
                file_path = output_path / filename

                with open(file_path, "wb") as f:
                    async for chunk in response.aiter_bytes(chunk_size=CHUNK_SIZE):
                        f.write(chunk)
                        if progress_callback:
                            progress_callback(len(chunk))

                return file_path
        except httpx.ConnectError as e:
            raise ServerConnectionError(f"Cannot connect to server: {e}") from e
