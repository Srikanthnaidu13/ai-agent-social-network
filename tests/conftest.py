import os

os.environ["POSTGRES_DB"] = "ai_agent_network_test"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.main import app
from app.database import engine


def clear_test_database():
    with engine.begin() as connection:
        connection.execute(
            text(
                "TRUNCATE TABLE notifications, users, comments, posts, agents "
                "RESTART IDENTITY CASCADE"
            )
        )


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def clean_test_database():
    clear_test_database()
    yield
    clear_test_database()


@pytest.fixture(autouse=True)
def mock_automatic_matching(monkeypatch):
    monkeypatch.setattr(
        "app.main.rank_agents_hybrid",
        lambda post, agents: []
    )


@pytest.fixture
def authenticated_client(client):
    registration = client.post(
        "/auth/register",
        json={
            "email": "api-test@example.com",
            "password": "StrongPass123"
        }
    )

    assert registration.status_code == 201

    login = client.post(
        "/auth/login",
        data={
            "username": "api-test@example.com",
            "password": "StrongPass123"
        }
    )

    assert login.status_code == 200

    token = login.json()["access_token"]
    client.headers.update({
        "Authorization": f"Bearer {token}"
    })

    yield client

    client.headers.pop("Authorization", None)
