"""
Module: app.core.config

Purpose:
    Define and expose the application's runtime configuration, sourced
    from environment variables (and, in local development, a ``.env``
    file), using a single validated Pydantic settings object.

Responsibilities:
    - Declare every configurable value the application needs (app
      metadata, database connection, JWT parameters, CORS, pagination
      defaults, logging level).
    - Validate configuration eagerly at process startup so misconfiguration
      fails fast with a clear error instead of surfacing later as a
      runtime bug.
    - Provide a single cached accessor (``get_settings``) suitable for use
      as a FastAPI dependency, avoiding scattered global state.

Usage:
    Do not instantiate ``Settings`` directly in application code. Always
    go through ``get_settings()`` so the same validated instance is reused:

        from fastapi import Depends
        from app.core.config import get_settings, Settings

        @router.get("/info")
        async def info(settings: Settings = Depends(get_settings)):
            return {"app_name": settings.app_name}

Example:
    >>> from app.core.config import get_settings
    >>> settings = get_settings()
    >>> settings.api_v1_prefix
    '/api/v1'

Dependencies:
    - pydantic-settings: environment/`.env` parsing and validation.

Notes:
    - ``get_settings`` is wrapped in ``functools.lru_cache`` so the
      environment is parsed exactly once per process; this is the
      standard FastAPI pattern for settings objects and keeps the
      dependency cheap to inject repeatedly.
    - Unknown environment variables (e.g. the ``POSTGRES_*`` values
      consumed only by docker-compose to bootstrap the database
      container) are intentionally ignored rather than rejected.

Author:
    TODO: Assign author name <author@example.com>
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Validated application configuration loaded from the environment.

    Purpose:
        Represent every environment-driven setting the application needs
        as a single, typed, validated object.

    Responsibilities:
        - Parse and type-check environment variables / ``.env`` entries.
        - Expose derived/computed convenience properties (e.g. a parsed
          list of CORS origins) without mutating the raw configuration.

    Usage example:
        >>> settings = Settings()
        >>> settings.jwt_algorithm
        'HS256'
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Application ---------------------------------------------------
    app_name: str = "TaskBook API"
    app_env: str = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    # --- Server (reference only; the ASGI server owns the real bind) ---
    host: str = "0.0.0.0"
    port: int = 8000

    # --- Database --------------------------------------------------------
    database_url: str
    database_echo: bool = False

    # --- JWT authentication ---------------------------------------------
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 30
    jwt_refresh_token_expire_days: int = 7

    # --- Password hashing --------------------------------------------------
    password_bcrypt_rounds: int = 12

    # --- CORS --------------------------------------------------------------
    cors_allow_origins: str = "*"

    # --- Pagination ----------------------------------------------------
    pagination_default_page_size: int = 20
    pagination_max_page_size: int = 100

    # --- Logging -------------------------------------------------------
    log_level: str = "INFO"

    @property
    def cors_origins_list(self) -> list[str]:
        """Return ``cors_allow_origins`` parsed into a list of origins.

        Args:
            None.

        Returns:
            list[str]: Trimmed, non-empty origin strings. Returns ``["*"]``
            unchanged if the raw setting is exactly ``"*"``.

        Raises:
            None.

        Example:
            >>> Settings(cors_allow_origins="http://a.com, http://b.com").cors_origins_list
            ['http://a.com', 'http://b.com']
        """
        if self.cors_allow_origins.strip() == "*":
            return ["*"]
        return [origin.strip() for origin in self.cors_allow_origins.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        """Return whether the application is running in production mode.

        Args:
            None.

        Returns:
            bool: True if ``app_env`` is ``"production"`` (case-insensitive).

        Raises:
            None.

        Example:
            >>> Settings(app_env="production").is_production
            True
        """
        return self.app_env.strip().lower() == "production"


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide, cached ``Settings`` instance.

    Args:
        None.

    Returns:
        Settings: The validated application configuration. The same
        instance is returned on every call within a process.

    Raises:
        pydantic.ValidationError: If required environment variables
            (e.g. ``DATABASE_URL``, ``JWT_SECRET_KEY``) are missing or
            malformed.

    Example:
        >>> from app.core.config import get_settings
        >>> get_settings() is get_settings()
        True
    """
    return Settings()
