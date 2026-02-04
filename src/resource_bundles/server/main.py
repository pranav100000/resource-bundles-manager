"""FastAPI application setup and exception handling."""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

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
_EXCEPTION_STATUS_CODES: dict[type[ResourceBundleError], int] = {
    BlobNotFoundError: 404,
    BundleNotFoundError: 404,
    HashMismatchError: 400,
    MissingBlobsError: 400,
}


def _create_error_response(exc: ResourceBundleError, status_code: int) -> JSONResponse:
    """Create a JSON error response from an exception."""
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
    """Application lifespan handler for startup/shutdown."""
    settings = Settings()
    logger.info("server.starting", storage_path=str(settings.storage_path))
    yield
    logger.info("server.shutdown")


def _register_exception_handlers(app: FastAPI) -> None:
    """Register all exception handlers on the app."""

    for exc_type, status_code in _EXCEPTION_STATUS_CODES.items():

        def make_handler(code: int):
            async def handler(_request: Request, exc: ResourceBundleError) -> JSONResponse:
                return _create_error_response(exc, code)

            return handler

        app.add_exception_handler(exc_type, make_handler(status_code))

    @app.exception_handler(ResourceBundleError)
    async def handle_generic_error(
        _request: Request, exc: ResourceBundleError
    ) -> JSONResponse:
        """Catch-all handler for unhandled ResourceBundleError subclasses."""
        logger.error(
            "unhandled_error",
            error=str(exc),
            code=exc.code,
            context=exc.context,
        )
        return _create_error_response(exc, 500)


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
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
