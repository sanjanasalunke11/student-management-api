import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app

TEST_DB = "test_students.db"
engine = create_engine(f"sqlite:///./{TEST_DB}", connect_args={"check_same_thread": False})
TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def override_get_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture(scope="session", autouse=True)
def cleanup():
    yield
    engine.dispose()
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)


client = TestClient(app)


def make(name="Asha", email="asha@example.com", roll="CS001", course="CSE"):
    return client.post("/students", json={
        "name": name, "email": email, "roll_number": roll, "course": course})


def test_create_and_get():
    r = make()
    assert r.status_code == 201
    sid = r.json()["id"]
    assert client.get(f"/students/{sid}").json()["roll_number"] == "CS001"
    assert len(client.get("/students").json()) == 1


def test_duplicates_rejected():
    make()
    assert make().status_code == 409


def test_invalid_email():
    assert make(email="not-an-email").status_code == 422


def test_not_found():
    assert client.get("/students/999").status_code == 404


def test_update_and_delete():
    sid = make().json()["id"]
    r = client.put(f"/students/{sid}", json={"course": "IT"})
    assert r.status_code == 200 and r.json()["course"] == "IT"
    assert client.delete(f"/students/{sid}").status_code == 200
    assert client.get(f"/students/{sid}").status_code == 404


def test_search_and_stats():
    make("A", "a@x.com", "CS001", "CSE")
    make("B", "b@x.com", "CS002", "CSE")
    make("C", "c@x.com", "IT001", "IT")
    assert len(client.get("/students/search", params={"roll_number": "CS"}).json()) == 2
    stats = client.get("/students/stats").json()
    assert stats["total_students"] == 3
    assert stats["course_wise_counts"] == {"CSE": 2, "IT": 1}


def test_search_by_name_email_and_validation():
    make("Asha Patil", "asha@x.com", "CS001", "CSE")
    make("Rohan Mehta", "rohan@x.com", "CS002", "CSE")
    assert len(client.get("/students/search", params={"q": "patil"}).json()) == 1
    assert len(client.get("/students/search", params={"q": "rohan@"}).json()) == 1
    assert len(client.get("/students/search", params={"q": "cs00"}).json()) == 2
    assert client.get("/students/search").status_code == 400
