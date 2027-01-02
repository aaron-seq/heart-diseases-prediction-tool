"""
Application configuration settings.
Handles environment variables and application settings.
"""

import ipaddress
from typing import Optional
from urllib.parse import urlsplit

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


VALID_LOG_LEVELS = frozenset(
    {"TRACE", "DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
)


class ApplicationSettings(BaseSettings):
    """Application configuration settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
        protected_namespaces=(),
        extra="forbid",
    )

    # API Settings
    api_title: str = "Heart Disease Prediction API"
    api_description: str = (
        "Non-clinical research prototype API (not for medical diagnosis or treatment)."
    )
    api_version: str = "2.0.0"
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # CORS and Host Settings
    allowed_origins: list[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
    ]
    allowed_hosts: list[str] = ["localhost", "127.0.0.1"]
    enable_credentials: bool = False

    # ML Model Settings
    model_path: str = "models/saved_models"

    # Logging Settings
    log_level: str = "INFO"
    log_file: Optional[str] = None
    log_rotation: str = "1 week"
    log_retention: str = "4 weeks"

    # Development Settings
    reload: bool = False

    @field_validator("allowed_origins")
    @classmethod
    def validate_allowed_origins(cls, origins: list[str]) -> list[str]:
        """Require explicit http(s) origins without wildcards, userinfo, or paths."""
        for origin in origins:
            if not isinstance(origin, str) or not origin or origin != origin.strip():
                raise ValueError(f"Invalid CORS origin: {origin!r}")
            if any(ord(ch) < 32 or ord(ch) == 127 for ch in origin):
                raise ValueError(
                    f"CORS origin must not contain control characters: {origin!r}"
                )
            if origin == "*" or "*" in origin:
                raise ValueError("Wildcard CORS origins are not allowed")
            parsed = urlsplit(origin)
            if parsed.scheme not in ("http", "https"):
                raise ValueError(f"CORS origin must use http or https: {origin!r}")
            if not parsed.hostname:
                raise ValueError(f"CORS origin must include a host: {origin!r}")
            _ = parsed.port
            if parsed.username is not None or parsed.password is not None:
                raise ValueError(f"CORS origin must not include userinfo: {origin!r}")
            if parsed.path or parsed.query or parsed.fragment:
                raise ValueError(
                    f"CORS origin must not include path, query, or fragment: {origin!r}"
                )
            if "?" in origin or "#" in origin or origin.endswith(":"):
                raise ValueError(
                    f"CORS origin must not include trailing delimiters: {origin!r}"
                )
        return origins

    @field_validator("allowed_hosts")
    @classmethod
    def validate_allowed_hosts(cls, hosts: list[str]) -> list[str]:
        """Disallow empty host lists, wildcards, schemes, paths, userinfo, and ports."""
        if not hosts:
            raise ValueError("allowed_hosts must not be empty")
        normalized_hosts: list[str] = []
        for host in hosts:
            if not isinstance(host, str):
                raise ValueError(f"Invalid allowed host: {host!r}")
            if any(ord(ch) < 32 or ord(ch) == 127 for ch in host):
                raise ValueError(
                    f"Allowed host must not contain control characters: {host!r}"
                )
            cleaned = host.strip()
            if not cleaned:
                raise ValueError(f"Invalid allowed host: {host!r}")
            if "*" in cleaned:
                raise ValueError(f"Wildcard allowed_hosts entry is not allowed: {host!r}")
            if any(ch in cleaned for ch in ("://", "/", "\\", "@", "?", "#")) or any(
                ch.isspace() for ch in cleaned
            ):
                raise ValueError(f"Allowed host must be a bare hostname or IP: {host!r}")
            try:
                ipaddress.ip_address(cleaned)
            except ValueError:
                if ":" in cleaned:
                    raise ValueError(
                        f"Allowed host must not include a port: {host!r}"
                    )
            normalized_hosts.append(cleaned)
        return normalized_hosts

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, level: str) -> str:
        """Normalize and validate log level against supported Uvicorn/Loguru levels."""
        normalized = level.strip().upper()
        if normalized not in VALID_LOG_LEVELS:
            raise ValueError(
                f"Invalid log_level {level!r}; expected one of {sorted(VALID_LOG_LEVELS)}"
            )
        return normalized


# Global settings instance
app_settings = ApplicationSettings()
