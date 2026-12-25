"""Test setup: a separate database (<name>_test) that is emptied after every test."""

import itertools
from collections.abc import Callable, Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app.agent import get_agent
from app.agent.mock import MockAgent
from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limit import limiter
from app.main import app
from app.models import Base

DEV_URL = make_url(settings.database_url)
TEST_URL = DEV_URL.set(database=f"{DEV_URL.database}_test")


def _ensure_test_database() -> None:
    admin = create_engine(DEV_URL, isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        exists = conn.scalar(text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": TEST_URL.database})
        if not exists:
            conn.execute(text(f'CREATE DATABASE "{TEST_URL.database}"'))
    admin.dispose()


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    _ensure_test_database()
    engine = create_engine(TEST_URL)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def session_factory(engine: Engine) -> Iterator[sessionmaker[Session]]:
    yield sessionmaker(bind=engine)
    tables = ", ".join(table.name for table in Base.metadata.sorted_tables)
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {tables} CASCADE"))


@pytest.fixture
def client(session_factory: sessionmaker[Session]) -> Iterator[TestClient]:
    def override_get_db() -> Iterator[Session]:
        with session_factory() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    # Tests run against the mock agent even after the real one is plugged into get_agent(),
    # so they stay fast, free and predictable. A test can still override it with its own agent.
    app.dependency_overrides[get_agent] = MockAgent
    limiter.reset()
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    limiter.reset()


@pytest.fixture
def register(client: TestClient) -> Callable[..., dict[str, str]]:
    """Creates a new user and returns the auth headers for them."""
    numbers = itertools.count(1)

    def _register(full_name: str = "Test User") -> dict[str, str]:
        response = client.post(
            "/api/auth/register",
            json={"email": f"user{next(numbers)}@example.com", "password": "correct-horse", "full_name": full_name},
        )
        assert response.status_code == 201, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return _register


@pytest.fixture
def auth(register: Callable[..., dict[str, str]]) -> dict[str, str]:
    return register()
