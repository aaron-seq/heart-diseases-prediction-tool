"""
FastAPI application main module.
Heart Disease Prediction API (non-clinical research prototype).
"""

from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from loguru import logger
from starlette.datastructures import MutableHeaders
import uvicorn

from .core.config import app_settings
from .core.logging import configure_logging, teardown_logging
from .core.request_limits import RequestBodyLimitMiddleware
from .api.endpoints import prediction, health
from .services.ml_service import ml_service


# More than the number of declared /predict fields, so each can be reported once.
MAX_VALIDATION_ERRORS = 20


def _security_headers(path: str) -> dict[str, str]:
    headers = {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Referrer-Policy": "no-referrer",
    }
    if path == "/api/v1" or path.startswith("/api/v1/"):
        headers["Cache-Control"] = "no-store"
    return headers


class SecurityHeadersMiddleware:
    """Add baseline security headers to all HTTP responses, including 400 host errors."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                for key, value in _security_headers(path).items():
                    headers[key] = value
            await send(message)

        await self.app(scope, receive, send_with_headers)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager for startup and shutdown events."""
    handler_ids = configure_logging()

    try:
        logger.info("Starting Heart Disease Prediction API...")

        try:
            await ml_service.initialize_service()
            if ml_service.is_model_loaded:
                logger.info("ML service initialized successfully")
            else:
                logger.warning(
                    "API started with an unavailable model; predictions return 503"
                )
        except Exception as error:
            logger.error("Failed to initialize ML service: {}", type(error).__name__)
            raise

        yield
    finally:
        logger.info("Shutting down Heart Disease Prediction API...")
        teardown_logging(handler_ids)


def create_application() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title=app_settings.api_title,
        description=app_settings.api_description,
        version=app_settings.api_version,
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    # Innermost middleware: 413 responses still get host, CORS, and security headers.
    app.add_middleware(RequestBodyLimitMiddleware)

    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.allowed_origins,
        allow_credentials=app_settings.enable_credentials,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type"],
    )

    # Add trusted host middleware for security
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=app_settings.allowed_hosts,
    )

    # Outermost middleware (Starlette LIFO) so security headers cover 400 host errors too.
    app.add_middleware(SecurityHeadersMiddleware)

    # Include API routers
    app.include_router(health.router, tags=["Health Checks"], prefix="/api/v1")

    app.include_router(
        prediction.router, tags=["Heart Disease Prediction"], prefix="/api/v1"
    )

    # Sanitize validation errors: omit raw input (prevents payload echo and NaN/Inf 500s)
    # and list a bounded number of errors.
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request, exc: RequestValidationError):
        sanitized_errors = [
            {
                "loc": list(err.get("loc", ())),
                "msg": str(err.get("msg", "Invalid value")),
                "type": str(err.get("type", "value_error")),
            }
            for err in exc.errors()[:MAX_VALIDATION_ERRORS]
        ]
        return JSONResponse(
            status_code=422,
            content={"detail": sanitized_errors},
            headers=_security_headers(request.url.path),
        )

    # Global exception handler
    @app.exception_handler(Exception)
    async def global_exception_handler(request, exc):
        logger.error("Global exception handler caught: {}", type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content={
                "detail": "Internal server error",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
            headers=_security_headers(request.url.path),
        )

    # Root endpoint
    @app.get("/", tags=["Root"])
    async def root():
        """Root endpoint with API information."""
        return {
            "message": "Heart Disease Prediction API",
            "version": app_settings.api_version,
            "description": app_settings.api_description,
            "docs_url": "/docs",
            "health_check": "/api/v1/health",
        }

    logger.info("FastAPI application created successfully")
    return app


# Create the application
app = create_application()


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=app_settings.api_host,
        port=app_settings.api_port,
        reload=app_settings.reload,
        log_level=app_settings.log_level.lower(),
    )
