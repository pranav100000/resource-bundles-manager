from contextlib import asynccontextmanager
from typing import AsyncGenerator, Callable, Awaitable

import structlog
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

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

# Map exception types to HTTP status codes
EXCEPTION_STATUS_CODES: dict[type[ResourceBundleError], int] = {
    BlobNotFoundError: 404,
    BundleNotFoundError: 404,
    HashMismatchError: 400,
    MissingBlobsError: 400,
}


def _create_error_response(exc: ResourceBundleError, status_code: int) -> JSONResponse:
    """Create a standardized JSON error response from an exception."""
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(
            detail=str(exc),
            code=exc.code,
            context=exc.context,
        ).model_dump(),
    )


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    settings = Settings()
    logger.info("server.starting", storage_path=str(settings.storage_path))
    yield
    logger.info("server.shutdown")


def _register_exception_handlers(app: FastAPI) -> None:
    """Register all exception handlers for the application."""

    for exc_type, status_code in EXCEPTION_STATUS_CODES.items():

        def make_handler(
            code: int,
        ) -> Callable[[Request, ResourceBundleError], Awaitable[JSONResponse]]:
            async def handler(_request: Request, exc: ResourceBundleError) -> JSONResponse:
                return _create_error_response(exc, code)

            return handler

        app.add_exception_handler(exc_type, make_handler(status_code))

    # Generic handler for any unhandled ResourceBundleError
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
        return _create_error_response(exc, 500)


def create_app() -> FastAPI:
    app = FastAPI(
        title="Resource Bundles API",
        description="Content-addressable storage for resource bundles",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.include_router(blobs.router)
    app.include_router(bundles.router)
    _register_exception_handlers(app)

    return app


app = create_app()
