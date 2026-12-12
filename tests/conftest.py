import os

os.environ["POSTGRES_DB"] = "ai_agent_network_test"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.main import app
from app.database import engine


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def clean_test_database():
    yield

    with engine.begin() as connection:
        connection.execute(
            text("TRUNCATE TABLE comments, posts, agents RESTART IDENTITY CASCADE")
        )
