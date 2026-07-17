"""Shared pytest fixtures: in-memory SQLite DB + seeded app client."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.seed import seed_all

TEST_DATABASE_URL = "sqlite://"

# StaticPool ensures all connections share the same in-memory database.
_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
Base.metadata.create_all(bind=_engine)

_TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=_engine)

# Seed once for the process
_seed_db = _TestingSessionLocal()
seed_all(_seed_db)
_seed_db.close()


def override_get_db():
    db = _TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


# Helpers — headers for seeded users
# id=4 Priya EMPLOYEE(BACKEND_DEVELOPER), manager=Rohan(id=2)
# id=5 Arjun EMPLOYEE(DEVOPS_ENGINEER),   manager=Rohan(id=2)
# id=2 Rohan MANAGER
# id=1 Admin  ADMIN
PRIYA = {"X-User-Id": "4"}
ARJUN = {"X-User-Id": "5"}
MANAGER = {"X-User-Id": "2"}
ADMIN = {"X-User-Id": "1"}
