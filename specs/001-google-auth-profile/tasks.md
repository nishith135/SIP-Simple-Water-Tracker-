# Tasks: Google Sign-In and Current User Profile

**Input**: Design documents from `/specs/001-google-auth-profile/`
**Prerequisites**: `plan.md` (required), `spec.md` (required), `data-model.md`, `contracts/api.md`

**Tests**: Included per `spec.md` (`SC-005`) and `.specify/memory/constitution.md` (Section 8: service main + failure tests and route tests with mocked Google token verification).

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., `US1`, `US2`, `US3`)
- Include exact file paths in descriptions

## Path Conventions

- **Backend service**: `backend/app/`, `backend/alembic/`, `backend/tests/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Initialize the `backend/` project skeleton, dependencies, and environment template

- [X] T001 Create backend directory structure and package markers in `backend/app/__init__.py`, `backend/app/core/__init__.py`, `backend/app/models/__init__.py`, `backend/app/schemas/__init__.py`, `backend/app/repositories/__init__.py`, `backend/app/services/__init__.py`, `backend/app/routes/__init__.py`, and `backend/tests/__init__.py`
- [X] T002 Create `backend/pyproject.toml` with Python 3.12, runtime dependencies (`fastapi`, `uvicorn[standard]`, `pydantic`, `sqlalchemy`, `alembic`, `psycopg[binary]`, `google-auth`, `PyJWT`), dev dependencies (`pytest`, `httpx`, `ruff`), and `ruff`/`pytest` configuration
- [X] T003 [P] Create `backend/.env.example` documenting `DATABASE_URL`, `GOOGLE_CLIENT_ID`, and `JWT_SECRET` without real credentials

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Implement `Settings` environment configuration loader (`DATABASE_URL`, `GOOGLE_CLIENT_ID`, `JWT_SECRET`) in `backend/app/core/config.py`
- [X] T005 Implement SQLAlchemy 2.0 `engine`, `SessionLocal`, `Base` (`DeclarativeBase`), and `get_db` generator dependency in `backend/app/core/database.py`
- [X] T006 Create `User` ORM model for table `users` in `backend/app/models/user.py` with exact column constraints: `id` (`Integer`, `PRIMARY KEY`, auto-increment), `name` (`String(255)`, `NOT NULL`), `email` (`String(255)`, `NOT NULL`, `UNIQUE`, indexed), `daily_goal_ml` (`Integer`, `NOT NULL`, default `2500`), `timezone` (`String(64)`, `NOT NULL`), `reminder_enabled` (`Boolean`, `NOT NULL`, default `false`), `reminder_start` (`Time`, `NOT NULL`, default `08:00:00`), `reminder_end` (`Time`, `NOT NULL`, default `22:00:00`), `reminder_interval_min` (`Integer`, `NOT NULL`, default `120`), `created_at` (`DateTime(timezone=True)`, `NOT NULL`, UTC `now()`)
- [X] T007 Configure Alembic in `backend/alembic.ini` and `backend/alembic/env.py` using `Settings.DATABASE_URL` and `Base.metadata`, and create initial migration in `backend/alembic/versions/0001_create_users_table.py`
- [X] T008 [P] Implement `create_access_token(user_id: int, secret: str) -> str` (HS256 JWT with `sub=str(user_id)`, `iat`, `exp` = now + 30 days) and `decode_access_token(token: str, secret: str) -> int` (raising HTTP `401` on invalid/expired token) in `backend/app/core/security.py`
- [X] T009 [P] Implement `UserRepository` (`get_by_email` with lowercase normalization, `get_by_id`, and `create`) in `backend/app/repositories/user_repository.py`
- [X] T010 [P] Create `UserResponse` Pydantic schema (`id`, `name`, `email`, `daily_goal_ml`, `timezone`, `reminder_enabled`, `reminder_start`, `reminder_end`, `reminder_interval_min`, `created_at`) in `backend/app/schemas/user.py`
- [X] T011 Initialize FastAPI application with consistent JSON `{"detail": "..."}` error handling in `backend/app/main.py`
- [X] T012 [P] Create shared test fixtures (`TestClient`, isolated DB session/repository setup, and mocked Google ID token verification helper) in `backend/tests/conftest.py`

**Checkpoint**: Foundation ready — user story implementation can now begin

---

## Phase 3: User Story 1 - First-Time Google Sign-In (Priority: P1) 🎯 MVP

**Goal**: Verify a Google ID token and IANA timezone on `POST /auth/google`, create a new user with default settings, and return a 30-day HS256 JWT and user profile.

**Independent Test**: Submit a valid mocked Google ID token for an unregistered email and a valid IANA timezone to `POST /auth/google`; verify one user record is created with all defaults (`daily_goal_ml=2500`, `reminder_enabled=false`, `reminder_start=08:00:00`, `reminder_end=22:00:00`, `reminder_interval_min=120`) and a valid 30-day JWT is returned; verify invalid/expired/unverified token returns `401` and invalid/missing timezone returns `422`.

### Implementation for User Story 1

- [X] T013 [P] [US1] Create `GoogleAuthRequest` (non-empty `id_token`, non-empty `timezone` validated via `zoneinfo.ZoneInfo` returning `422` if invalid) and `TokenResponse` (`access_token`, `token_type="bearer"`, `user: UserResponse`) Pydantic schemas in `backend/app/schemas/auth.py`
- [X] T014 [US1] Implement `AuthService` with constructor DI (`user_repo: UserRepository`, `settings: Settings`), `verify_google_token` (calling `google.oauth2.id_token.verify_oauth2_token`, requiring `email_verified` and non-empty `email`, falling back to email local-part if `name` is missing/empty, raising `401` on invalid/expired/unverified token), and `authenticate_google_user` (creating new user with defaults and issuing 30-day JWT) in `backend/app/services/auth_service.py`
- [X] T015 [US1] Implement `POST /auth/google` route handler (injecting `AuthService` via FastAPI `Depends`, zero business logic in route) in `backend/app/routes/auth.py` and register the auth router in `backend/app/main.py`

### Tests for User Story 1

- [X] T016 [P] [US1] Add unit tests for `AuthService` first-time sign-in, missing-name fallback to email local-part, and invalid/expired/unverified Google token `401` rejection in `backend/tests/test_auth_service.py`
- [X] T017 [P] [US1] Add route tests for `POST /auth/google` (valid first-time sign-in `200` with defaults and 30-day JWT, invalid/expired Google token `401`, invalid/missing/blank IANA timezone `422`) in `backend/tests/test_auth_routes.py`

**Checkpoint**: User Story 1 (`POST /auth/google` first-time sign-in) is independently functional and tested

---

## Phase 4: User Story 2 - Returning User Cross-Device Sign-In (Priority: P1)

**Goal**: Recognize returning users by normalized lowercase email, reuse their existing account without creating duplicates or overwriting stored settings, and issue a fresh 30-day JWT.

**Independent Test**: Sign in twice with the same Google email (including differing email casing and a different device timezone on the second sign-in); verify only one user record exists and stored settings (`timezone`, `daily_goal_ml`, reminder fields) are preserved.

### Implementation for User Story 2

- [X] T018 [US2] Ensure `AuthService.authenticate_google_user` in `backend/app/services/auth_service.py` normalizes email lookup, returns the existing user without creating a duplicate or overwriting stored settings (`timezone`, `daily_goal_ml`, reminder preferences), and issues a fresh 30-day JWT

### Tests for User Story 2

- [X] T019 [P] [US2] Add unit tests in `backend/tests/test_auth_service.py` verifying returning user sign-in with mixed-case email and a different device timezone reuses the single existing user record and preserves stored settings
- [X] T020 [P] [US2] Add route tests in `backend/tests/test_auth_routes.py` verifying repeated `POST /auth/google` calls for the same email create only one user row and preserve existing user settings

**Checkpoint**: User Stories 1 AND 2 both work independently and pass tests

---

## Phase 5: User Story 3 - Retrieve Current User Profile (Priority: P2)

**Goal**: Expose `GET /me` protected by a single `get_current_user` Bearer JWT dependency that returns only the authenticated user's profile and rejects missing/malformed/invalid/expired tokens with `401`.

**Independent Test**: Call `GET /me` with a valid 30-day JWT and verify only that user's profile fields are returned; call without a token or with a malformed, invalid, or >30-day expired token and verify `401`; verify user A's token never returns user B's data.

### Implementation for User Story 3

- [X] T021 [US3] Implement `get_current_user` FastAPI dependency in `backend/app/core/security.py` (reading Bearer token, calling `decode_access_token`, fetching user via `UserRepository.get_by_id`, raising `401` if token is missing/malformed/invalid/expired or user is not found, and returning `UserResponse`)
- [X] T022 [US3] Implement `GET /me` route handler using `Depends(get_current_user)` in `backend/app/routes/me.py` and register the `me` router in `backend/app/main.py`

### Tests for User Story 3

- [X] T023 [P] [US3] Add route tests in `backend/tests/test_auth_routes.py` verifying `GET /me` returns the authenticated user's profile (`200`), rejects missing/malformed/invalid/30-day-expired tokens (`401`), and enforces strict user A vs. user B data isolation

**Checkpoint**: All user stories (US1, US2, US3) are independently functional and tested

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Final verification of linting, formatting, type hints, and test suite across `backend/`

- [X] T024 [P] Run `ruff check` and `ruff format --check` across `backend/` and resolve any lint, formatting, or type-hint issues
- [X] T025 Run `pytest` across `backend/tests/` and verify all unit and route tests pass without skipped assertions

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion — BLOCKS all user stories
- **User Story 1 (Phase 3)**: Depends on Foundational (Phase 2)
- **User Story 2 (Phase 4)**: Depends on User Story 1 (`AuthService` and `POST /auth/google` in `backend/app/services/auth_service.py` and `backend/app/routes/auth.py`)
- **User Story 3 (Phase 5)**: Depends on Foundational (Phase 2) (`security.py`, `UserRepository`, `UserResponse`, `main.py`); can be developed in parallel with US1/US2 once Phase 2 is complete
- **Polish (Phase 6)**: Depends on all user stories (Phases 3–5) being complete

### Parallel Opportunities

- **Phase 1**: `T003` can run in parallel with `T001`/`T002`
- **Phase 2**: `T008`, `T009`, `T010`, and `T012` can run in parallel after `T004`–`T006`
- **Phase 3 (US1)**: `T013` can run in parallel with Foundation tail; `T016` and `T017` can run in parallel after `T014`–`T015`
- **Phase 4 (US2)**: `T019` and `T020` can run in parallel after `T018`
- **Phase 5 (US3)**: Can run in parallel with Phase 3/4 once Phase 2 is complete

---

## Parallel Example: User Story 1

```bash
# After Phase 2 is complete, start US1 schema and service:
Task: "T013 [P] [US1] Create GoogleAuthRequest and TokenResponse in backend/app/schemas/auth.py"

# After T014 and T015 are complete, run US1 unit and route tests in parallel:
Task: "T016 [P] [US1] Add unit tests for AuthService in backend/tests/test_auth_service.py"
Task: "T017 [P] [US1] Add route tests for POST /auth/google in backend/tests/test_auth_routes.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (`T001`–`T003`)
2. Complete Phase 2: Foundational (`T004`–`T012`)
3. Complete Phase 3: User Story 1 (`T013`–`T017`)
4. **STOP and VALIDATE**: Run `pytest` on US1 tests and verify `POST /auth/google` creates a user and returns a 30-day JWT

### Incremental Delivery

1. Setup + Foundational → Core skeleton, `users` migration, JWT helpers, and `UserRepository` ready
2. Add User Story 1 → First-time Google sign-in (`POST /auth/google`)
3. Add User Story 2 → Returning user cross-device sign-in (deduplication & settings preservation)
4. Add User Story 3 → Protected profile retrieval (`GET /me`)
5. Run Polish (`ruff` + full `pytest` suite)
