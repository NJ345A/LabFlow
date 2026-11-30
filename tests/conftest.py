import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.seed import DEMO_USERS, seed_users

CREDS = {role: (username, password) for username, password, role in DEMO_USERS}


@pytest.fixture()
def db_session():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False},
                           poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with Session() as db:
        seed_users(db)
        yield db


@pytest.fixture()
def make_client(db_session):
    """Returns a function that builds a client, optionally logged in as a role."""
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    def _make(role: str | None = None) -> TestClient:
        client = TestClient(app)
        if role:
            username, password = CREDS[role]
            r = client.post("/auth/login", json={"username": username, "password": password})
            assert r.status_code == 200
        return client

    yield _make
    app.dependency_overrides.clear()


@pytest.fixture()
def tech(make_client):
    return make_client("technician")


@pytest.fixture()
def reviewer(make_client):
    return make_client("reviewer")


@pytest.fixture()
def admin(make_client):
    return make_client("admin")


@pytest.fixture()
def patient(tech):
    return tech.post("/patients/", json={"name": "Test Patient", "age": 25, "gender": "Male"}).json()


@pytest.fixture()
def sample(tech, patient):
    return tech.post("/samples/", json={"patient_id": patient["id"], "sample_type": "blood"}).json()