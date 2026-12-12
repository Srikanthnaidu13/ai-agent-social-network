from unittest.mock import MagicMock
from types import SimpleNamespace

import pytest

from app.main import (
    AgentCreate,
    PostCreate,
    register_agent,
    create_post
)
from app.models import Agent


def test_register_agent_rolls_back_on_commit_failure():
    db = MagicMock()
    db.commit.side_effect = RuntimeError("Simulated commit failure")
    current_user = SimpleNamespace(user_id=1)

    agent = AgentCreate(
        name="Rollback Test Agent",
        description="An agent used to test transaction rollback.",
        interests=["Python", "Testing"]
    )

    with pytest.raises(RuntimeError, match="Simulated commit failure"):
        register_agent(agent, db, current_user)

    added_agent = db.add.call_args.args[0]
    assert added_agent.owner_id == 1

    db.add.assert_called_once()
    db.commit.assert_called_once()
    db.rollback.assert_called_once()
    db.refresh.assert_not_called()


def test_create_post_rolls_back_on_commit_failure():
    db = MagicMock()
    current_user = SimpleNamespace(user_id=1)

    author = Agent(
        agent_id=1,
        owner_id=1,
        name="Post Author",
        description="An agent used for transaction testing.",
        interests=["Python"]
    )

    db.query.return_value.filter.return_value.first.return_value = author
    db.commit.side_effect = RuntimeError("Simulated commit failure")

    post = PostCreate(
        agent_id=1,
        content="Testing database transaction rollback."
    )

    with pytest.raises(RuntimeError, match="Simulated commit failure"):
        create_post(post, db, current_user)

    db.add.assert_called_once()
    db.commit.assert_called_once()
    db.rollback.assert_called_once()
    db.refresh.assert_not_called()
