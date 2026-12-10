from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings
from app.core.database import Base, get_db
from app.main import app
from app.repositories.user_repository import UserRepository

TEST_GOOGLE_CLIENT_ID = "test-google-client-id"
TEST_JWT_SECRET = "test-jwt-secret-key-with-sufficient-length"


@pytest.fixture()
def test_settings() -> Settings:
    """Return isolated application settings for tests."""
    return Settings(
        database_url="sqlite:///:memory:",
        google_client_id=TEST_GOOGLE_CLIENT_ID,
        jwt_secret=TEST_JWT_SECRET,
    )


@pytest.fixture()
def db_session() -> Iterator[Session]:
    """Provide an isolated in-memory SQLite session per test."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    session_local = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    session = session_local()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def user_repo(db_session: Session) -> UserRepository:
    """Provide a UserRepository backed by the test database session."""
    return UserRepository(db_session)


@pytest.fixture()
def client(db_session: Session, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    """Provide a FastAPI TestClient with overridden DB dependency and test env vars."""
    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    monkeypatch.setenv("GOOGLE_CLIENT_ID", TEST_GOOGLE_CLIENT_ID)
    monkeypatch.setenv("JWT_SECRET", TEST_JWT_SECRET)

    def _override_get_db() -> Iterator[Session]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
