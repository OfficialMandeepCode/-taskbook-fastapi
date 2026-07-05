# Installing TaskBook API

This guide walks through installing and running the TaskBook API from a completely clean machine. It assumes no prior knowledge of the project.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Prerequisites](#prerequisites)
3. [Required Software](#required-software)
4. [Python Version](#python-version)
5. [PostgreSQL Requirements](#postgresql-requirements)
6. [Docker Installation](#docker-installation)
7. [Local Development Setup](#local-development-setup)
8. [Virtual Environment](#virtual-environment)
9. [Dependency Installation](#dependency-installation)
10. [Environment Variable Configuration](#environment-variable-configuration)
11. [Database Configuration](#database-configuration)
12. [Alembic Migration Commands](#alembic-migration-commands)
13. [Running the Server](#running-the-server)
14. [Running with Docker](#running-with-docker)
15. [Production Deployment](#production-deployment)
16. [Docker Production Deployment](#docker-production-deployment)
17. [Environment Variables Explained](#environment-variables-explained)
18. [Common Errors](#common-errors)
19. [Troubleshooting](#troubleshooting)
20. [Frequently Asked Questions](#frequently-asked-questions)
21. [Health Check Verification](#health-check-verification)
22. [API Documentation Access](#api-documentation-access)
23. [Useful Commands](#useful-commands)
24. [Maintenance Tips](#maintenance-tips)

---

## Project Overview

TaskBook API is a production-ready REST API, built with FastAPI, PostgreSQL, SQLAlchemy 2.x (async), and JWT authentication, that lets users register, authenticate, and manage their own tasks and categories. Every resource is scoped to the authenticated user; no user can read or modify another user's data.

There are two supported ways to run the project:

- **Docker Compose** (recommended for the fastest path to a running system; installs PostgreSQL and the API together).
- **Local Python virtual environment** (recommended when actively developing/debugging application code).

---

## Prerequisites

You need administrative access on your machine to install software, and either:

- Docker and Docker Compose (for the Docker path), **or**
- Python 3.11+ and a local or remote PostgreSQL 14+ server (for the local path).

Git is not required to run the project (this directory is delivered as a plain folder), but is recommended for tracking your own changes.

---

## Required Software

| Software | Minimum Version | Purpose |
|---|---|---|
| Python | 3.11 | Runs the application |
| PostgreSQL | 14 | Primary datastore |
| Docker Engine | 24.x | Containerized development/production |
| Docker Compose | v2 (`docker compose`, no hyphen) | Orchestrates the API + database containers |
| pip | Bundled with Python | Installs Python dependencies |

## Python Version

The project targets **Python 3.11+** (uses `StrEnum`, PEP 604 union types like `str | None`, and modern SQLAlchemy 2.x typing). Check your version:

```bash
python3 --version
```

If you need to install/upgrade Python, use your OS package manager, [pyenv](https://github.com/pyenv/pyenv), or download from [python.org](https://www.python.org/downloads/).

## PostgreSQL Requirements

- PostgreSQL 14 or newer.
- A database and a role (user) with privileges to create tables, indexes, and enum types in that database.
- If you already have PostgreSQL installed locally, you only need to create a database and user (see [Database Configuration](#database-configuration)). Otherwise, let Docker Compose provision PostgreSQL for you (see [Running with Docker](#running-with-docker)).

## Docker Installation

Install Docker Desktop (Windows/Mac) or Docker Engine + the Compose plugin (Linux) from the [official Docker documentation](https://docs.docker.com/get-docker/). Verify the install:

```bash
docker --version
docker compose version
```

---

## Local Development Setup

Clone or copy the project to your machine, then `cd` into the project root (the directory containing `requirements.txt`):

```bash
cd "TaskBook Fast Api"
```

## Virtual Environment

Create and activate an isolated Python environment so project dependencies don't affect other Python projects on your machine:

```bash
python3 -m venv .venv

# Linux / macOS
source .venv/bin/activate

# Windows (PowerShell)
.venv\Scripts\Activate.ps1
```

Your shell prompt should now show `(.venv)`.

## Dependency Installation

For running the app only:

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

For development (adds pytest, ruff, black, mypy, httpx, aiosqlite on top of the production set):

```bash
pip install -r requirements.txt -r requirements-dev.txt
```

## Environment Variable Configuration

Copy the example environment file and edit it:

```bash
cp .env.example .env
```

At minimum, set:

- `DATABASE_URL` — your PostgreSQL connection string (see below).
- `JWT_SECRET_KEY` — a long, random secret. Generate one with:
  ```bash
  python3 -c "import secrets; print(secrets.token_urlsafe(64))"
  ```

Never commit `.env` to version control (it is already listed in `.gitignore`).

## Database Configuration

### Option A: Use Docker Compose's PostgreSQL (simplest)

Skip this section and go to [Running with Docker](#running-with-docker); the `postgres` service is created automatically using the `POSTGRES_*` values in your `.env`.

### Option B: Use a local/self-managed PostgreSQL

Create the database and user (adjust names/password as needed; these must match what you put in `.env`):

```sql
CREATE USER taskbook_user WITH PASSWORD 'change_me_super_secret';
CREATE DATABASE taskbook_db OWNER taskbook_user;
```

Then set, in `.env`:

```env
DATABASE_URL=postgresql+asyncpg://taskbook_user:change_me_super_secret@localhost:5432/taskbook_db
```

## Alembic Migration Commands

The schema is created and evolved via Alembic. With your virtual environment activated and `.env` configured:

```bash
# Apply every migration up to the latest ("head")
alembic upgrade head

# Check the currently applied revision
alembic current

# View migration history
alembic history

# Generate a new migration after changing a model (review the output before applying!)
alembic revision --autogenerate -m "describe your change"

# Roll back the most recent migration
alembic downgrade -1
```

Alembic reads `DATABASE_URL` from the same `app.core.config.Settings` object the application uses (see `alembic/env.py`), so there is only one place to configure the database connection.

## Running the Server

With dependencies installed, `.env` configured, and migrations applied:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

- `--reload` restarts the server on code changes; omit it for a production-like run.
- The API is now available at `http://localhost:8000`.

---

## Running with Docker

From the project root, with `.env` present (copy from `.env.example` first):

```bash
docker compose up --build
```

This starts two containers:

- `postgres` — PostgreSQL 16, with a named volume for persistence.
- `api` — the FastAPI app, running `alembic upgrade head` automatically before starting `uvicorn --reload` with your source code bind-mounted for live reload.

Stop the stack with `Ctrl+C`, then:

```bash
docker compose down        # stop and remove containers, keep the database volume
docker compose down -v     # stop and remove containers AND wipe the database volume
```

---

## Production Deployment

For a bare-metal/VM deployment without Docker:

1. Provision Python 3.11+, PostgreSQL 14+, and a process manager (e.g. `systemd`).
2. Install only production dependencies: `pip install -r requirements.txt`.
3. Set `.env` with `APP_ENV=production`, `DEBUG=false`, a strong `JWT_SECRET_KEY`, and your production `DATABASE_URL`.
4. Apply migrations: `alembic upgrade head`.
5. Run with gunicorn + uvicorn workers behind a reverse proxy (nginx, Caddy, or a cloud load balancer) that terminates TLS:
   ```bash
   gunicorn app.main:app -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000 --workers 4
   ```
6. Point your reverse proxy at `127.0.0.1:8000` (or the container/service address) and expose only port 443 (HTTPS) publicly.

## Docker Production Deployment

Use the production Compose profile, which builds the `production` Dockerfile stage (gunicorn + uvicorn workers, no bind-mounted source, no `--reload`) and keeps PostgreSQL off the host network:

```bash
docker compose -f docker-compose.prod.yml up --build -d
docker compose -f docker-compose.prod.yml logs -f api
docker compose -f docker-compose.prod.yml down
```

Ensure `.env` has production-grade values (`APP_ENV=production`, `DEBUG=false`, a strong `JWT_SECRET_KEY`, and strong PostgreSQL credentials) before running this. Put a TLS-terminating reverse proxy in front of the `api` service's published port in any real deployment.

---

## Environment Variables Explained

| Variable | Default | Description |
|---|---|---|
| `APP_NAME` | `TaskBook API` | Shown in OpenAPI docs and the health check. |
| `APP_ENV` | `development` | `development` \| `staging` \| `production`. |
| `DEBUG` | `true` | Must be `false` in production. |
| `API_V1_PREFIX` | `/api/v1` | Prefix under which every router is mounted. |
| `HOST` / `PORT` | `0.0.0.0` / `8000` | Reference values for manual `uvicorn` runs. |
| `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` | — | Used by docker-compose to initialize the PostgreSQL container. |
| `POSTGRES_HOST` / `POSTGRES_PORT` | `localhost` / `5432` | Documentation-only; the app reads `DATABASE_URL` directly. |
| `DATABASE_URL` | — | Full async SQLAlchemy connection string, e.g. `postgresql+asyncpg://user:pass@host:5432/db`. |
| `DATABASE_ECHO` | `false` | Log every SQL statement (very verbose; debugging only). |
| `JWT_SECRET_KEY` | — | Secret used to sign/verify JWTs. Must be long and random. |
| `JWT_ALGORITHM` | `HS256` | JWT signing algorithm. |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Access token lifetime. |
| `JWT_REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Refresh token lifetime. |
| `PASSWORD_BCRYPT_ROUNDS` | `12` | bcrypt work factor for password hashing. |
| `CORS_ALLOW_ORIGINS` | `*` | Comma-separated allowed origins, or `*` for local dev. |
| `PAGINATION_DEFAULT_PAGE_SIZE` | `20` | Default page size on list endpoints. |
| `PAGINATION_MAX_PAGE_SIZE` | `100` | Upper bound clients can request. |
| `LOG_LEVEL` | `INFO` | `DEBUG` \| `INFO` \| `WARNING` \| `ERROR` \| `CRITICAL`. |

---

## Common Errors

**`pydantic_core.ValidationError: DATABASE_URL / JWT_SECRET_KEY field required`**
`.env` is missing or was not found. Confirm it exists in the project root and that you ran commands from that directory.

**`sqlalchemy.exc.OperationalError: connection refused` / `password authentication failed`**
PostgreSQL is not running, is unreachable at the host/port in `DATABASE_URL`, or the credentials don't match. If using Docker Compose, ensure `postgres` is healthy (`docker compose ps`) before the `api` service starts (compose already waits on this via `depends_on: condition: service_healthy`).

**`relation "users" does not exist` (or similar for other tables)**
Migrations were never applied. Run `alembic upgrade head` (or restart the Docker Compose stack, which runs it automatically).

**`ModuleNotFoundError: No module named 'app'`**
You're running commands from the wrong directory, or your virtual environment isn't activated. Run commands from the project root with `.venv` activated.

**`401 Unauthorized` on every protected endpoint**
The `Authorization: Bearer <token>` header is missing, the access token expired (default 30 minutes), or you're using a refresh token where an access token is required.

**`bcrypt` version warning from passlib**
Harmless on the pinned versions in `requirements.txt` (`bcrypt==4.0.1`); passlib 1.7.4 is not compatible with bcrypt 4.1+, so do not upgrade `bcrypt` independently of `passlib`.

---

## Troubleshooting

1. **Confirm the app boots at all**: `curl http://localhost:8000/health`. A `200` with `"success": true` means the process is up.
2. **Check container logs** (Docker path): `docker compose logs -f api` and `docker compose logs -f postgres`.
3. **Check migration state**: `alembic current` should show the head revision id.
4. **Re-run against a clean database** if state looks corrupted (development only — this destroys data): `docker compose down -v && docker compose up --build`.
5. **Verify environment variables are actually loaded**: add a temporary `print(get_settings())` (never leave this in committed code, since it would log the JWT secret and database credentials).

## Frequently Asked Questions

**Do I need to install PostgreSQL manually?**
No — `docker compose up` provisions PostgreSQL for you. Manual installation is only needed if you want the API and database to run outside Docker.

**Can I use SQLite instead of PostgreSQL?**
The application is designed for PostgreSQL, and the Alembic migration uses PostgreSQL-specific types (native `UUID`, native `ENUM`). The automated test suite uses an in-memory SQLite database purely for test isolation and speed; that setup is internal to `tests/conftest.py` and is not a supported deployment target.

**How do I reset my local database?**
Docker: `docker compose down -v` (deletes the volume) then `docker compose up --build`. Manual PostgreSQL: drop and recreate the database, then `alembic upgrade head`.

**How do I create an initial user?**
`POST /api/v1/auth/register` with a JSON body of `{"email": "...", "password": "..."}`, or use the interactive docs (see below).

**Where do I change the JWT expiry?**
`JWT_ACCESS_TOKEN_EXPIRE_MINUTES` and `JWT_REFRESH_TOKEN_EXPIRE_DAYS` in `.env`.

## Health Check Verification

```bash
curl http://localhost:8000/health
```

Expected response:

```json
{
  "success": true,
  "message": "Service is healthy.",
  "data": { "app_name": "TaskBook API", "version": "1.0.0", "environment": "development" },
  "meta": null
}
```

This endpoint does not check database connectivity; it only confirms the process is running and serving requests. The Docker images additionally define a container-level `HEALTHCHECK` that calls this same endpoint.

## API Documentation Access

Once the server is running:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- Raw OpenAPI schema: `http://localhost:8000/openapi.json`

To authenticate in Swagger UI: call `POST /api/v1/auth/register`, then `POST /api/v1/auth/login` (or use the "Authorize" button, which drives the same OAuth2 Password flow), and paste the resulting access token when prompted.

## Useful Commands

```bash
# Run the test suite
pytest

# Run tests with coverage
pytest --cov=app

# Lint
ruff check .

# Format
black .

# Type-check
mypy app

# Tail Docker logs
docker compose logs -f api

# Open a shell inside the running API container
docker compose exec api sh

# Open a psql shell inside the running database container
docker compose exec postgres psql -U <POSTGRES_USER> -d <POSTGRES_DB>
```

## Maintenance Tips

- Rotate `JWT_SECRET_KEY` periodically in production; doing so immediately invalidates every outstanding access and refresh token, so plan for a coordinated re-login.
- Run `alembic upgrade head` as part of every deployment, before the new application version starts serving traffic (the provided Docker Compose `command` already does this).
- Keep `requirements.txt`/`requirements-dev.txt` pins reviewed periodically for security advisories; `passlib` and `bcrypt` are pinned together deliberately (see [Common Errors](#common-errors)) — upgrade them as a pair after testing.
- Back up the PostgreSQL volume/database on a schedule appropriate to your deployment; the named Docker volume (`postgres_data`) is not itself a backup strategy.
- Monitor the `X-Process-Time-Ms` response header and the structured request logs (`app.request` logger) for latency regressions.
