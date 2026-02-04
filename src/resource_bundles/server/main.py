from contextlib import asynccontextmanager
from typing import AsyncGenerator

import structlog
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from resource_bundles.server.auth.database import UserDatabase
from resource_bundles.server.auth.routes import router as auth_router
from resource_bundles.server.auth.routes import set_auth_service
from resource_bundles.server.auth.service import AuthService
from resource_bundles.server.config import Settings
from resource_bundles.server.routes import blobs, bundles
from resource_bundles.shared.exceptions import (
    BlobNotFoundError,
    BundleNotFoundError,
    HashMismatchError,
    MissingBlobsError,
    ResourceBundleError,
)
from resource_bundles.shared.models import ErrorResponse

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    settings = Settings()
    logger.info("server.starting", storage_path=str(settings.storage_path))

    # Initialize authentication
    user_db = UserDatabase(settings.db_path)
    auth_service = AuthService(user_db, settings.secret_key)
    set_auth_service(auth_service)
    logger.info("auth.initialized", db_path=str(settings.db_path))

    yield
    logger.info("server.shutdown")


def create_app() -> FastAPI:
    app = FastAPI(  # pylint: disable=redefined-outer-name
        title="Resource Bundles API",
        description="Content-addressable storage for resource bundles",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.include_router(auth_router)
    app.include_router(blobs.router)
    app.include_router(bundles.router)

    @app.exception_handler(BlobNotFoundError)
    async def handle_blob_not_found(
        _request: Request, exc: BlobNotFoundError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=404,
            content=ErrorResponse(
                detail=str(exc),
                code=exc.code,
                context=exc.context,
            ).model_dump(),
        )

    @app.exception_handler(BundleNotFoundError)
    async def handle_bundle_not_found(
        _request: Request, exc: BundleNotFoundError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=404,
            content=ErrorResponse(
                detail=str(exc),
                code=exc.code,
                context=exc.context,
            ).model_dump(),
        )

    @app.exception_handler(HashMismatchError)
    async def handle_hash_mismatch(
        _request: Request, exc: HashMismatchError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=400,
            content=ErrorResponse(
                detail=str(exc),
                code=exc.code,
                context=exc.context,
            ).model_dump(),
        )

    @app.exception_handler(MissingBlobsError)
    async def handle_missing_blobs(
        _request: Request, exc: MissingBlobsError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=400,
            content=ErrorResponse(
                detail=str(exc),
                code=exc.code,
                context=exc.context,
            ).model_dump(),
        )

    @app.exception_handler(ResourceBundleError)
    async def handle_resource_bundle_error(
        _request: Request, exc: ResourceBundleError
    ) -> JSONResponse:
        logger.error(
            "unhandled_error",
            error=str(exc),
            code=exc.code,
            context=exc.context,
        )
        return JSONResponse(
            status_code=500,
            content=ErrorResponse(
                detail=str(exc),
                code=exc.code,
                context=exc.context,
            ).model_dump(),
        )

    return app


app = create_app()
