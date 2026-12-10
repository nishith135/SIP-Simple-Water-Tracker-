# Sip development instructions

## Feature workflow

- Follow the [Sip constitution](.specify/memory/constitution.md) and the Spec Kit sequence: specify → plan → tasks → implement. Work from the feature's `spec.md`, `plan.md`, and `tasks.md` under `specs/`. Check `contracts/` and `data-model.md` when changing an API or its data model.

## Backend setup and checks

- Use Python 3.12 or newer. From `backend/`, install the backend and its development tools with `python -m pip install -e '.[dev]'` in an active virtual environment.
- For local API development, copy `backend/.env.example` to `backend/.env` and configure `DATABASE_URL`, `GOOGLE_CLIENT_ID`, and `JWT_SECRET`. Use a local PostgreSQL database and the `postgresql+psycopg://` URL scheme. From `backend/`, apply local migrations with `python -m alembic upgrade head` and start the API with `python -m uvicorn app.main:app --reload`.
- From `backend/`, run `python -m pytest`, `python -m ruff check .`, and `python -m ruff format --check .`. Configuration for pytest and Ruff lives in `backend/pyproject.toml`.

## Backend conventions

- Register new routers in `backend/app/main.py`. Put HTTP handlers in `app/routes/`, business rules in `app/services/`, SQLAlchemy queries in `app/repositories/`, ORM mappings in `app/models/`, and Pydantic request and response types in `app/schemas/`. Preserve the API's `{"detail": "message"}` error format.
- Reuse `get_current_user` from `app/core/security.py` for user-authenticated routes. Check the [auth and profile API contract](specs/001-google-auth-profile/contracts/api.md) when changing `POST /auth/google` or `GET /me`.
- Place PostgreSQL schema changes in `backend/alembic/versions/`. Store timestamps in UTC and use the user's stored timezone for calendar-day calculations.
- Reuse the fixtures in `backend/tests/conftest.py` for service and route tests. The route fixture uses FastAPI `TestClient` and overrides `get_db` with an in-memory SQLite session. Mock Google token verification in auth tests.
