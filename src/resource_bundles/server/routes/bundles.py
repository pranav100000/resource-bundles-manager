import io
import tarfile
from typing import Annotated, Generator

from fastapi import APIRouter, Depends, Path
from fastapi.responses import StreamingResponse

from resource_bundles.server.dependencies import get_bundle_service, get_storage
from resource_bundles.server.services.bundle_service import BundleService
from resource_bundles.server.storage.base import StorageBackend
from resource_bundles.shared.constants import BUNDLE_ID_LENGTH
from resource_bundles.shared.models import (
    Bundle,
    BundleListResponse,
    CreateBundleRequest,
    CreateBundleResponse,
)

router = APIRouter(prefix="/bundles", tags=["bundles"])


@router.post("", response_model=CreateBundleResponse, status_code=201)
def create_bundle(
    request: CreateBundleRequest,
    service: Annotated[BundleService, Depends(get_bundle_service)],
) -> CreateBundleResponse:
    return service.create(request)


@router.get("", response_model=BundleListResponse)
def list_bundles(
    service: Annotated[BundleService, Depends(get_bundle_service)],
) -> BundleListResponse:
    return BundleListResponse(bundles=service.list_all())


@router.get("/{bundle_id}", response_model=Bundle)
def get_bundle(
    bundle_id: Annotated[str, Path(pattern=rf"^[a-f0-9]{{{BUNDLE_ID_LENGTH}}}$")],
    service: Annotated[BundleService, Depends(get_bundle_service)],
) -> Bundle:
    return service.get(bundle_id)


def _generate_tarball(
    bundle: Bundle, storage: StorageBackend
) -> Generator[bytes, None, None]:
    buffer = io.BytesIO()

    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        for file_entry in bundle.files:
            info = tarfile.TarInfo(name=file_entry.path)
            info.size = file_entry.size

            with storage.read_blob(file_entry.hash) as blob:
                tar.addfile(info, blob)

            buffer.seek(0)
            data = buffer.read()
            if data:
                yield data
            buffer.seek(0)
            buffer.truncate()

    buffer.seek(0)
    remaining = buffer.read()
    if remaining:
        yield remaining


@router.get("/{bundle_id}/download")
def download_bundle(
    bundle_id: Annotated[str, Path(pattern=rf"^[a-f0-9]{{{BUNDLE_ID_LENGTH}}}$")],
    service: Annotated[BundleService, Depends(get_bundle_service)],
    storage: Annotated[StorageBackend, Depends(get_storage)],
) -> StreamingResponse:
    bundle = service.get(bundle_id)

    return StreamingResponse(
        _generate_tarball(bundle, storage),
        media_type="application/gzip",
        headers={
            "Content-Disposition": f'attachment; filename="bundle_{bundle_id}.tar.gz"'
        },
    )
