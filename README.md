# TaskBook API

A production-ready REST API for managing personal tasks, categories, and authenticated user accounts, built with FastAPI, PostgreSQL, SQLAlchemy 2.x (async), and JWT authentication.

For installation instructions, see [INSTALLING.md](INSTALLING.md).

---

## Table of Contents

- [Project Overview](#project-overview)
- [Features](#features)
- [Technology Stack](#technology-stack)
- [Architecture Overview](#architecture-overview)
- [Folder Structure](#folder-structure)
- [Explanation of Every Folder](#explanation-of-every-folder)
- [Explanation of Every File](#explanation-of-every-file)
- [Request Lifecycle](#request-lifecycle)
- [Authentication Flow](#authentication-flow)
- [Authorization Flow](#authorization-flow)
- [JWT Flow](#jwt-flow)
- [Dependency Injection Flow](#dependency-injection-flow)
- [Database Design](#database-design)
- [Entity Relationships](#entity-relationships)
- [API Modules](#api-modules)
- [Error Handling Strategy](#error-handling-strategy)
- [Generic Response Strategy](#generic-response-strategy)
- [Validation Strategy](#validation-strategy)
- [Logging Strategy](#logging-strategy)
- [Middleware Overview](#middleware-overview)
- [Docker Architecture](#docker-architecture)
- [Configuration Management](#configuration-management)
- [Coding Standards](#coding-standards)
- [Development Guidelines](#development-guidelines)
- [Future Improvements](#future-improvements)
- [API Endpoint Summary](#api-endpoint-summary)
- [Sample Requests](#sample-requests)
- [Sample Responses](#sample-responses)
- [Project Screenshots](#project-screenshots)
- [License](#license)
- [Contribution Guide](#contribution-guide)

---

## Project Overview

TaskBook lets a user register an account, authenticate, and manage a private list of tasks organized into categories, each with a status and priority. Every endpoint enforces that a user can only ever see or modify data they own. The codebase follows a strict layered architecture (routers → services → repositories → database) so business rules, data access, and HTTP concerns never mix.

## Features

- Email/password registration with bcrypt password hashing.
- OAuth2 Password Bearer login issuing a JWT access token and a JWT refresh token.
- Refresh-token rotation: each use of a refresh token revokes it and issues a new one.
- Logout (refresh token revocation) and "change password" (which revokes every outstanding refresh token).
- Per-user categories (CRUD), with per-user unique names.
- Per-user tasks (CRUD) with title, description, category, status, priority, and due date.
- Task filtering by status/priority/category, case-insensitive title search, sorting, and pagination.
- A single generic success response envelope and a single generic error envelope across the entire API.
- Centralized exception handling — no endpoint ever leaks a raw stack trace.
- Structured request/response logging and a response-time header.
- Async SQLAlchemy 2.x + PostgreSQL, with Alembic migrations.
- Docker Compose profiles for development (live reload) and production (gunicorn + uvicorn workers).
- An automated pytest suite covering authentication, tasks, and categories.

## Technology Stack

| Concern | Choice |
|---|---|
| Web framework | FastAPI (async) |
| ASGI server | uvicorn (dev), gunicorn + `UvicornWorker` (prod) |
| Validation | Pydantic v2 |
| ORM | SQLAlchemy 2.x (async) |
| Database driver | asyncpg |
| Database | PostgreSQL 14+ |
| Migrations | Alembic (async `env.py`) |
| Password hashing | passlib (bcrypt backend) |
| JWT | PyJWT |
| Config | pydantic-settings (`.env`-driven) |
| Testing | pytest, pytest-asyncio, httpx (ASGI transport), aiosqlite |
| Containerization | Docker, Docker Compose |

## Architecture Overview

The application follows a layered architecture, each layer depending only on the layer(s) below it:

```
Router  →  Service  →  Repository  →  Database (SQLAlchemy models)
  ↑            ↑             ↑
Schemas    Exceptions     Core (config/security/logging)
```

- **Routers** (`app/routers`) parse/validate the HTTP request (via Pydantic schemas), call exactly one service method, and wrap the result in the generic response envelope. They contain no business logic.
- **Services** (`app/services`) contain all business rules: ownership checks, uniqueness checks, cross-entity validation, and orchestration across multiple repositories. They raise typed exceptions (`app/exceptions/base.py`) instead of returning error sentinels.
- **Repositories** (`app/repositories`) are the only layer that builds SQLAlchemy queries. They know nothing about HTTP or business rules.
- **Models** (`app/models`) are the SQLAlchemy ORM mapping of the database schema.
- **Dependencies** (`app/dependencies`) wire the above together for FastAPI's dependency injection: a request-scoped database session, repository/service factories, the current-user resolver, and pagination parameters.
- **Core** (`app/core`) holds cross-cutting primitives with no business logic: settings, password hashing, JWT encode/decode, logging setup, and shared constants.

## Folder Structure

```
TaskBook Fast Api/
├── alembic/                  # Alembic migration environment and versions
│   ├── versions/
│   ├── env.py
│   └── script.py.mako
├── app/
│   ├── core/                 # config, security, logging, constants
│   ├── database/             # declarative Base, mixins, async engine/session
│   ├── models/                # SQLAlchemy ORM models
│   ├── schemas/               # Pydantic request/response models
│   ├── repositories/          # data-access layer (one per aggregate)
│   ├── services/               # business logic layer
│   ├── dependencies/           # FastAPI DI: db session, auth, providers, pagination
│   ├── middleware/              # request logging, response timing
│   ├── exceptions/              # exception hierarchy + centralized handlers
│   ├── validators/               # shared Pydantic validation functions
│   ├── utils/                     # small stateless helpers (pagination, datetime)
│   ├── routers/                    # FastAPI routers (HTTP layer)
│   ├── __init__.py
│   └── main.py                      # application factory / entrypoint
├── tests/                     # pytest suite
├── Dockerfile                  # multi-stage: base / development / production
├── docker-compose.yml            # development profile
├── docker-compose.prod.yml         # production profile
├── alembic.ini
├── requirements.txt
├── requirements-dev.txt
├── pyproject.toml
├── .env.example
├── INSTALLING.md
└── README.md
```

## Explanation of Every Folder

| Folder | Responsibility |
|---|---|
| `app/core` | Settings, password hashing, JWT creation/validation, logging configuration, shared constants. No FastAPI or database imports. |
| `app/database` | The SQLAlchemy declarative `Base`, reusable mixins (UUID primary key, timestamps), and the async engine/session factory. |
| `app/models` | One module per table: `User`, `Category`, `Task`, `RefreshToken`, plus the `TaskStatus`/`TaskPriority` enums. |
| `app/schemas` | Pydantic v2 request/response models, plus the generic `ApiResponse`/`ErrorResponse` envelopes. |
| `app/repositories` | One repository per aggregate root; the only place SQLAlchemy `select`/`update` statements are written. |
| `app/services` | Business logic: ownership enforcement, uniqueness rules, partial-update semantics, cross-entity validation. |
| `app/dependencies` | `Depends()`-compatible factories: database session, repository/service providers, current-user resolver, pagination parameters. |
| `app/middleware` | ASGI middleware for request/response logging and response timing. |
| `app/exceptions` | The `AppException` hierarchy and the centralized FastAPI exception handlers. |
| `app/validators` | Reusable Pydantic `AfterValidator` functions (password strength, non-blank strings). |
| `app/utils` | Small stateless helpers: pagination metadata math, UTC datetime helpers. |
| `app/routers` | FastAPI `APIRouter`s: the HTTP adapter layer, one module per bounded area. |
| `alembic` | Alembic's migration environment (`env.py`) and the versioned migration scripts. |
| `tests` | The pytest suite and its shared fixtures (`conftest.py`). |

## Explanation of Every File

### `app/core`
- `config.py` — `Settings` (pydantic-settings) and the cached `get_settings()` accessor; every environment variable the app reads is declared here.
- `security.py` — `hash_password`/`verify_password` (bcrypt via passlib) and `create_access_token`/`create_refresh_token`/`decode_token` (PyJWT).
- `logging.py` — `configure_logging()`/`get_logger()`; a single formatter/handler shared by the app and uvicorn's own loggers.
- `constants.py` — `ApiTag` (OpenAPI tags) and `Message` (reusable success-message strings).

### `app/database`
- `base.py` — `Base`, `UUIDPrimaryKeyMixin`, `TimestampMixin`.
- `session.py` — the async engine and `async_session_factory`.

### `app/models`
- `enums.py` — `TaskStatus`, `TaskPriority`.
- `user.py` — `User` (email, hashed password, profile fields, relationships).
- `category.py` — `Category` (per-user unique name).
- `task.py` — `Task` (title/description/status/priority/due date, owned by a user, filed under a category).
- `refresh_token.py` — `RefreshToken` (persisted `jti`/expiry/revoked flag, making JWT refresh tokens revocable).

### `app/schemas`
- `response.py` — `ApiResponse[T]`, `PaginationMeta`, `ErrorResponse`, `ErrorDetail`, `success_response()`.
- `auth.py` — `TokenResponse`, `RefreshTokenRequest`, `LogoutRequest`.
- `user.py` — `UserCreate`, `UserResponse`, `ChangePasswordRequest`.
- `category.py` — `CategoryCreate`, `CategoryUpdate`, `CategoryResponse`.
- `task.py` — `TaskCreate`, `TaskUpdate`, `TaskResponse`.

### `app/repositories`
- `base.py` — `BaseRepository[ModelType]` (`get_by_id`, `add`, `delete`).
- `user_repository.py` — `get_by_email`.
- `category_repository.py` — ownership-scoped `get_by_id_for_user`, `get_by_name_for_user`, `list_for_user`.
- `task_repository.py` — ownership-scoped lookups plus the filter/search/sort/paginate query and `count_by_category`.
- `refresh_token_repository.py` — `get_by_jti`, `revoke`, `revoke_all_for_user`.

### `app/services`
- `auth_service.py` — registration, login, token issuance, refresh-token rotation, logout.
- `user_service.py` — profile retrieval, password change (revokes all sessions).
- `category_service.py` — category CRUD, uniqueness enforcement, delete-blocked-while-in-use rule.
- `task_service.py` — task CRUD, category-ownership validation, partial updates, filtered listing.

### `app/dependencies`
- `database.py` — `get_db()`, the request-scoped session with commit/rollback semantics.
- `providers.py` — repository/service factory functions for `Depends()`.
- `auth.py` — the OAuth2 scheme and `get_current_user()`.
- `pagination.py` — `PaginationParams`/`get_pagination_params()`.

### `app/middleware`
- `logging_middleware.py` — `RequestLoggingMiddleware`.
- `timing_middleware.py` — `TimingMiddleware` (`X-Process-Time-Ms` header).

### `app/exceptions`
- `base.py` — `AppException` and its subclasses (`NotFoundException`, `DuplicateEntryException`, `AuthenticationException`, `AuthorizationException`, `BusinessRuleViolationException`, `DatabaseOperationException`).
- `handlers.py` — `register_exception_handlers(app)`.

### `app/validators`
- `common_validators.py` — `validate_password_strength`, `validate_non_blank_string`.

### `app/utils`
- `pagination_utils.py` — `build_pagination_meta`.
- `datetime_utils.py` — `utc_now`, `ensure_utc`.

### `app/routers`
- `auth_router.py` — `/auth/register`, `/auth/login`, `/auth/refresh`, `/auth/logout`.
- `user_router.py` — `/users/me`, `/users/me/change-password`.
- `category_router.py` — `/categories` CRUD.
- `task_router.py` — `/tasks` CRUD + filter/search/sort/paginate.

### Root files
- `app/main.py` — the `create_app()` factory: middleware, exception handlers, routers, `/health`, and the `app` instance uvicorn/gunicorn load.
- `alembic/env.py` — wires Alembic to `app.core.config` and `app.database.base.Base.metadata`.
- `alembic/versions/0001_initial_schema.py` — creates `users`, `categories`, `tasks`, `refresh_tokens`.
- `Dockerfile` — `base` / `development` / `production` build stages.
- `docker-compose.yml` / `docker-compose.prod.yml` — development and production container orchestration.
- `requirements.txt` / `requirements-dev.txt` — pinned runtime / development dependencies.
- `pyproject.toml` — black/ruff/mypy/pytest configuration.
- `.env.example` — documented template for `.env`.

## Request Lifecycle

1. The ASGI server receives the HTTP request.
2. `RequestLoggingMiddleware` logs the incoming request, then `TimingMiddleware` starts a timer (Starlette invokes middleware in reverse registration order, so logging wraps timing wraps CORS wraps routing).
3. CORS middleware applies the configured origin policy.
4. FastAPI resolves the matched router function's dependencies: pagination parameters, `get_current_user` (which itself resolves `get_db` → a repository), and a service (built from one or more repositories, all sharing the same request-scoped session).
5. Pydantic validates the request body/query parameters against the router's schema; a validation failure short-circuits straight to the exception handler.
6. The router function calls exactly one service method.
7. The service applies business rules and calls one or more repositories, which execute SQLAlchemy statements against the shared session.
8. On successful return from the router, `get_db` commits the transaction; on any raised exception, it rolls back.
9. The router wraps the result in `ApiResponse`/`success_response()`; any raised `AppException`/validation error/unexpected exception is instead caught by the handlers in `app.exceptions.handlers` and turned into `ErrorResponse`.
10. `TimingMiddleware` stamps `X-Process-Time-Ms`; `RequestLoggingMiddleware` logs the completed response and its status code.

## Authentication Flow

1. `POST /api/v1/auth/register` — `AuthService.register` checks the email is unique, hashes the password, and persists the user.
2. `POST /api/v1/auth/login` — OAuth2 Password Bearer form (`username`=email, `password`). `AuthService.authenticate` verifies the hash, then `issue_tokens` creates and returns an access/refresh token pair, persisting the refresh token's `jti`/expiry.
3. `POST /api/v1/auth/refresh` — exchanges a valid, unrevoked refresh token for a new pair; the presented token is revoked in the same call (rotation).
4. `POST /api/v1/auth/logout` — revokes a specific refresh token.
5. `POST /api/v1/users/me/change-password` — verifies the current password, sets a new hash, and revokes every outstanding refresh token for that user.

## Authorization Flow

Every protected route depends on `get_current_user` (`app/dependencies/auth.py`), which resolves the bearer token to a `User`. From there, every service method that reads/writes a `Category` or `Task` takes the caller's `user_id` explicitly and every repository query filters by it — there is no code path that can fetch another user's row, even by guessing its UUID (a 404, not a 403, is returned, so existence of another user's resource is not leaked either).

## JWT Flow

- Access tokens: `type=access`, short-lived (`JWT_ACCESS_TOKEN_EXPIRE_MINUTES`, default 30 minutes), required on every protected endpoint via `Authorization: Bearer <token>`.
- Refresh tokens: `type=refresh`, long-lived (`JWT_REFRESH_TOKEN_EXPIRE_DAYS`, default 7 days), carry a unique `jti` claim persisted in the `refresh_tokens` table so they can be revoked (logout, password change) or rotated (refresh) — a capability plain stateless JWTs don't otherwise have.
- `app/core/security.py` is the only module that encodes/decodes JWTs; `decode_token` enforces both signature/expiry validity and the expected `type` claim, so a refresh token can never be used where an access token is required, or vice versa.

## Dependency Injection Flow

`app/dependencies/database.py:get_db` opens one `AsyncSession` per request and commits/rolls it back at the end. `app/dependencies/providers.py` builds repositories from that session and services from those repositories, all via `Depends()`, so multiple services used within the same request share one session/transaction. `app/dependencies/auth.py:get_current_user` and `app/dependencies/pagination.py:get_pagination_params` are the other two reusable dependencies routers declare directly.

## Database Design

All tables use a client-generated UUIDv4 primary key (`id`) rather than an auto-incrementing integer, so resource identifiers are not sequentially enumerable. `created_at`/`updated_at` are added by `TimestampMixin` on every table.

- **users**: `email` (unique), `hashed_password`, `full_name`, `is_active`.
- **categories**: `name`, `user_id` (FK → users, cascade delete); unique on `(user_id, name)`.
- **tasks**: `title`, `description`, `status` (enum), `priority` (enum), `due_date`, `user_id` (FK → users, cascade delete), `category_id` (FK → categories, `RESTRICT` — a category with tasks cannot be deleted).
- **refresh_tokens**: `user_id` (FK → users, cascade delete), `jti` (unique), `expires_at`, `revoked`.

## Entity Relationships

```
User (1) ──── (N) Category
User (1) ──── (N) Task
User (1) ──── (N) RefreshToken
Category (1) ─ (N) Task            [ON DELETE RESTRICT: a category in use cannot be deleted]
```

## API Modules

| Router | Prefix | Purpose |
|---|---|---|
| Authentication | `/api/v1/auth` | Register, login, refresh, logout. |
| Users | `/api/v1/users` | Current user's profile and password. |
| Categories | `/api/v1/categories` | Per-user category CRUD. |
| Tasks | `/api/v1/tasks` | Per-user task CRUD, filter/search/sort/paginate. |

## Error Handling Strategy

Every raised `AppException` subclass, every `RequestValidationError`, every framework `HTTPException`, and any unanticipated exception are all funneled through the handlers registered in `app/exceptions/handlers.py`, and all produce the same `ErrorResponse` shape (`success`, `message`, `error_code`, optional `errors[]`). Unanticipated exceptions are logged with a full traceback server-side (`logger.exception`) and returned to the client as a generic, detail-free HTTP 500 — no stack trace or internal message ever reaches the client.

## Generic Response Strategy

Every successful endpoint returns `ApiResponse[T]`: `{"success": true, "message": "...", "data": T | null, "meta": PaginationMeta | null}`. List endpoints populate `meta`; everything else leaves it `null`. No endpoint returns a bare model or list directly.

## Validation Strategy

Pydantic v2 validates every request body and query parameter before a router function body runs. Domain-specific rules (password complexity, non-blank text) live in `app/validators/common_validators.py` as reusable `AfterValidator` functions, applied via `typing.Annotated`, so the same rule is defined once and reused across schemas.

## Logging Strategy

`app/core/logging.py` configures a single formatter/handler for the whole process (including uvicorn's own loggers) from `LOG_LEVEL`. `app/middleware/logging_middleware.py` logs one line per request start and one per response (method, path, status, duration); the auth/database layers log through the same configuration for warnings (auth failures) and errors (unexpected exceptions), never logging secrets, passwords, or full tokens.

## Middleware Overview

Registered in `app/main.py`, innermost first: `CORSMiddleware` → `TimingMiddleware` → `RequestLoggingMiddleware` (outermost, since Starlette applies middleware in reverse registration order — the last-added middleware sees the request first and the response last).

## Docker Architecture

`Dockerfile` defines three stages: `base` (OS packages, non-root user), `development` (installs dev+prod dependencies, runs `uvicorn --reload`), and `production` (installs prod-only dependencies, runs `gunicorn` with `UvicornWorker`s). `docker-compose.yml` builds the `development` target with the source bind-mounted for live reload; `docker-compose.prod.yml` builds the `production` target with no bind mount and keeps PostgreSQL off the host network. Both run `alembic upgrade head` before starting the server.

## Configuration Management

All configuration flows through `app.core.config.Settings` (pydantic-settings), sourced from environment variables / `.env`, and accessed exclusively via the cached `get_settings()` — there is no other global configuration state in the codebase.

## Coding Standards

PEP 8 / PEP 257, full type hints, `async`/`await` throughout the I/O path, SOLID/DRY/KISS, and strict separation of concerns between routers/services/repositories. Every module carries a documentation header (purpose, responsibilities, usage, example, dependencies, notes); every public class/function carries an Args/Returns/Raises/Example docstring. Tooling: `black` (formatting), `ruff` (linting), `mypy` (type checking) — configured in `pyproject.toml`.

## Development Guidelines

- Business logic belongs in `app/services`, never in a router or repository.
- A repository method takes the ownership/filter arguments it needs explicitly; never fetch-then-filter-in-Python for ownership checks.
- Raise a typed exception from `app.exceptions.base`; never construct an `HTTPException` or a raw `JSONResponse` outside of `app.exceptions.handlers`.
- Add a new environment variable to `Settings`, `.env.example`, and the [Environment Variables Explained](INSTALLING.md#environment-variables-explained) table together.
- Any model change requires a new Alembic migration (`alembic revision --autogenerate -m "..."`), reviewed before committing — autogenerate is a starting point, not a guarantee.

## Future Improvements

- Role-based access control (e.g. an admin role) if multi-tenant administration is ever required.
- Rate limiting on `/auth/login` and `/auth/register` to slow down credential-stuffing/enumeration attempts.
- An email-verification step before an account can log in.
- Structured (JSON) logging output for direct ingestion by a log aggregator.
- OpenTelemetry tracing across the request → service → repository → database path.

## API Endpoint Summary

| Method | Path | Auth required | Description |
|---|---|---|---|
| POST | `/api/v1/auth/register` | No | Register a new user |
| POST | `/api/v1/auth/login` | No | Obtain an access/refresh token pair |
| POST | `/api/v1/auth/refresh` | No (refresh token) | Rotate a refresh token for a new pair |
| POST | `/api/v1/auth/logout` | No (refresh token) | Revoke a refresh token |
| GET | `/api/v1/users/me` | Yes | Get the caller's profile |
| POST | `/api/v1/users/me/change-password` | Yes | Change the caller's password |
| POST | `/api/v1/categories` | Yes | Create a category |
| GET | `/api/v1/categories` | Yes | List the caller's categories |
| GET | `/api/v1/categories/{id}` | Yes | Get a category |
| PUT | `/api/v1/categories/{id}` | Yes | Rename a category |
| DELETE | `/api/v1/categories/{id}` | Yes | Delete a category (blocked while in use) |
| POST | `/api/v1/tasks` | Yes | Create a task |
| GET | `/api/v1/tasks` | Yes | List/filter/search/sort/paginate tasks |
| GET | `/api/v1/tasks/{id}` | Yes | Get a task |
| PATCH | `/api/v1/tasks/{id}` | Yes | Partially update a task |
| DELETE | `/api/v1/tasks/{id}` | Yes | Delete a task |
| GET | `/health` | No | Liveness/readiness check |

## Sample Requests

Register:
```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "alice@example.com", "password": "Str0ngPass!1", "full_name": "Alice"}'
```

Login (note: form-encoded, not JSON):
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -d "username=alice@example.com&password=Str0ngPass!1"
```

Create a task (replace `$TOKEN` and `$CATEGORY_ID`):
```bash
curl -X POST http://localhost:8000/api/v1/tasks \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title": "Write report", "category_id": "'"$CATEGORY_ID"'", "priority": "high"}'
```

List tasks with filters:
```bash
curl "http://localhost:8000/api/v1/tasks?status=pending&priority=high&page=1&page_size=20" \
  -H "Authorization: Bearer $TOKEN"
```

## Sample Responses

Success (single resource):
```json
{
  "success": true,
  "message": "Task created successfully.",
  "data": {
    "id": "6daabe04-1bd9-4cd7-a961-420b168cdad2",
    "title": "Write report",
    "description": null,
    "status": "pending",
    "priority": "high",
    "due_date": null,
    "category_id": "881fd541-16f1-4581-a115-a03fbf7f43c7",
    "user_id": "2f0221d9-219c-4e85-a896-f54bb6bb591d",
    "created_at": "2026-01-01T00:00:00Z",
    "updated_at": "2026-01-01T00:00:00Z"
  },
  "meta": null
}
```

Success (paginated list):
```json
{
  "success": true,
  "message": "Tasks fetched successfully.",
  "data": [ { "...": "..." } ],
  "meta": { "page": 1, "page_size": 20, "total_items": 1, "total_pages": 1 }
}
```

Error:
```json
{
  "success": false,
  "message": "Task not found.",
  "error_code": "NOT_FOUND",
  "errors": null
}
```

## Project Screenshots

_Add screenshots of the Swagger UI (`/docs`) and sample requests here._

## License

_This project's license has not yet been decided. Add a `LICENSE` file and reference it here before distribution._

## Contribution Guide

1. Create a virtual environment and install dev dependencies (`pip install -r requirements.txt -r requirements-dev.txt`).
2. Run `ruff check .`, `black .`, `mypy app`, and `pytest` before opening a change for review.
3. Follow the layering rules in [Development Guidelines](#development-guidelines) — no business logic in routers, no raw SQL/ORM queries outside `app/repositories`.
4. Add or update tests under `tests/` for any behavior change.
5. Add an Alembic migration for any model change, and review the autogenerated SQL before committing it.
6. Keep module/class/function docstrings up to date — every file, class, and public function must be documented per this project's standard.
