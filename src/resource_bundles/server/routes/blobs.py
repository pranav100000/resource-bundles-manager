from typing import Annotated

from fastapi import APIRouter, Depends, File, Path, UploadFile

from resource_bundles.server.dependencies import get_blob_service
from resource_bundles.server.services.blob_service import BlobService
from resource_bundles.shared.constants import HASH_LENGTH
from resource_bundles.shared.models import (
    BlobCheckRequest,
    BlobCheckResponse,
    BlobUploadResponse,
)

router = APIRouter(prefix="/blobs", tags=["blobs"])


@router.post("/check", response_model=BlobCheckResponse)
def check_blobs(
    request: BlobCheckRequest,
    service: Annotated[BlobService, Depends(get_blob_service)],
) -> BlobCheckResponse:
    return service.check_existence(request)


@router.post(
    "/{hash_value}",
    response_model=BlobUploadResponse,
    responses={400: {"description": "Hash mismatch"}},
)
async def upload_blob(
    hash_value: Annotated[str, Path(pattern=rf"^[a-f0-9]{{{HASH_LENGTH}}}$")],
    file: Annotated[UploadFile, File()],
    service: Annotated[BlobService, Depends(get_blob_service)],
) -> BlobUploadResponse:
    return service.upload(hash_value, file.file)
