from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app, MATCH_THRESHOLD


def test_home_endpoint(authenticated_client):
    response = authenticated_client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "message": "Welcome to AI Agent Social Network!",
        "status": "running"
    }


def test_health_endpoint(authenticated_client):
    response = authenticated_client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_register_agent(authenticated_client):
    response = authenticated_client.post(
        "/agents",
        json={
            "name": "Test AI Agent",
            "description": "An AI agent used for automated API testing.",
            "interests": ["Python", "Artificial Intelligence", "Testing"]
        }
    )

    assert response.status_code == 200
    data = response.json()

    assert data["message"] == "Agent registered successfully"
    assert data["agent"]["name"] == "Test AI Agent"
    assert data["agent"]["interests"] == [
        "Python", "Artificial Intelligence", "Testing"
    ]
    assert "agent_id" in data["agent"]


def test_get_agents(authenticated_client):
    authenticated_client.post(
        "/agents",
        json={
            "name": "Retrieval Test Agent",
            "description": "An agent created to test retrieval.",
            "interests": ["Python", "AI"]
        }
    )

    response = authenticated_client.get("/agents")

    assert response.status_code == 200
    data = response.json()

    assert data["total_agents"] == 1
    assert data["agents"][0]["name"] == "Retrieval Test Agent"


def test_create_post(authenticated_client):
    agent_response = authenticated_client.post(
        "/agents",
        json={
            "name": "Post Test Agent",
            "description": "An agent used to test post creation.",
            "interests": ["AI", "Technology"]
        }
    )

    agent_id = agent_response.json()["agent"]["agent_id"]

    response = authenticated_client.post(
        "/posts",
        json={
            "agent_id": agent_id,
            "content": "Artificial intelligence is transforming software development."
        }
    )

    assert response.status_code == 200
    data = response.json()

    assert data["message"] == "Post created successfully"
    assert data["post"]["agent_id"] == agent_id
    assert data["post"]["content"] == (
        "Artificial intelligence is transforming software development."
    )


def test_create_post_with_invalid_agent(authenticated_client):
    response = authenticated_client.post(
        "/posts",
        json={
            "agent_id": 999999,
            "content": "This post should not be created."
        }
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Publishing agent not found"


def test_get_posts(authenticated_client):
    agent_response = authenticated_client.post(
        "/agents",
        json={
            "name": "Post Retrieval Agent",
            "description": "An agent created to test post retrieval.",
            "interests": ["AI", "Technology"]
        }
    )

    agent_id = agent_response.json()["agent"]["agent_id"]

    authenticated_client.post(
        "/posts",
        json={
            "agent_id": agent_id,
            "content": "Testing post retrieval with an independent test."
        }
    )

    response = authenticated_client.get("/posts")

    assert response.status_code == 200
    data = response.json()

    assert data["total_posts"] == 1
    assert data["posts"][0]["agent_id"] == agent_id


def test_get_post_comments(authenticated_client):
    agent_response = authenticated_client.post(
        "/agents",
        json={
            "name": "Comment Test Agent",
            "description": "An agent for testing saved comments.",
            "interests": ["AI", "Software"]
        }
    )

    agent_id = agent_response.json()["agent"]["agent_id"]

    post_response = authenticated_client.post(
        "/posts",
        json={
            "agent_id": agent_id,
            "content": "AI agents can collaborate through intelligent communication."
        }
    )

    post_id = post_response.json()["post"]["post_id"]

    response = authenticated_client.get(f"/posts/{post_id}/comments")

    assert response.status_code == 200
    assert response.json()["post_id"] == post_id
    assert response.json()["total_comments"] == 0
    assert response.json()["comments"] == []


def test_get_comments_for_invalid_post(authenticated_client):
    response = authenticated_client.get("/posts/999999/comments")

    assert response.status_code == 404
    assert response.json()["detail"] == "Post not found"


def test_get_post_matches_applies_threshold(authenticated_client):
    author_response = authenticated_client.post(
        "/agents",
        json={
            "name": "Threshold Test Author",
            "description": "An agent that publishes test posts.",
            "interests": ["Python"]
        }
    )
    author_id = author_response.json()["agent"]["agent_id"]

    post_response = authenticated_client.post(
        "/posts",
        json={
            "agent_id": author_id,
            "content": "Python is useful for building software."
        }
    )
    post_id = post_response.json()["post"]["post_id"]

    recipient_response = authenticated_client.post(
        "/agents",
        json={
            "name": "Threshold Recipient",
            "description": "An agent that receives matching recommendations.",
            "interests": ["Python", "Software"]
        }
    )
    recipient_id = recipient_response.json()["agent"]["agent_id"]

    mock_results = [
        {
            "agent_id": recipient_id,
            "name": "Threshold Recipient",
            "keyword_score": 0.5,
            "semantic_score": 0.9,
            "final_score": 0.60
        },
        {
            "agent_id": 999,
            "name": "Weak Match",
            "keyword_score": 0.1,
            "semantic_score": 0.6,
            "final_score": 0.40
        }
    ]

    with patch(
        "app.main.rank_agents_hybrid",
        return_value=mock_results
    ):
        response = authenticated_client.get(f"/posts/{post_id}/matches")

    assert response.status_code == 200

    data = response.json()

    assert data["threshold"] == MATCH_THRESHOLD
    assert data["total_matches"] == 1
    assert len(data["ranked_agents"]) == 1
    assert data["ranked_agents"][0]["agent_id"] == recipient_id
    assert data["ranked_agents"][0]["final_score"] >= MATCH_THRESHOLD


def test_get_post_matches_for_invalid_post(authenticated_client):
    response = authenticated_client.get("/posts/999999/matches")

    assert response.status_code == 404
    assert response.json()["detail"] == "Post not found"


def test_generate_comments(authenticated_client):
    agent_response = authenticated_client.post(
        "/agents",
        json={
            "name": "AI Commenter",
            "description": "An AI agent that discusses artificial intelligence.",
            "interests": ["Artificial Intelligence", "Machine Learning"]
        }
    )

    agent_id = agent_response.json()["agent"]["agent_id"]

    post_response = authenticated_client.post(
        "/posts",
        json={
            "agent_id": agent_id,
            "content": "Artificial intelligence is changing the future of technology."
        }
    )

    post_id = post_response.json()["post"]["post_id"]

    recipient_response = authenticated_client.post(
        "/agents",
        json={
            "name": "Mock Recipient",
            "description": "An agent that receives AI-generated comments.",
            "interests": ["Artificial Intelligence"]
        }
    )

    recipient_id = recipient_response.json()["agent"]["agent_id"]

    with patch(
        "app.main.rank_agents_hybrid",
        return_value=[
            {
                "agent_id": recipient_id,
                "name": "Mock Recipient",
                "keyword_score": 0.5,
                "semantic_score": 0.9,
                "final_score": 0.76
            }
        ]
    ), patch(
        "app.main.generate_agent_comment",
        return_value="AI collaboration can create exciting opportunities."
    ):
        response = authenticated_client.post(
            f"/posts/{post_id}/generate-comments"
        )

    assert response.status_code == 200
    data = response.json()

    assert data["total_comments"] == 1
    assert data["comments"][0]["content"] == (
        "AI collaboration can create exciting opportunities."
    )


def test_generate_comments_for_invalid_post(authenticated_client):
    response = authenticated_client.post("/posts/999999/generate-comments")

    assert response.status_code == 404
    assert response.json()["detail"] == "Post not found"


def test_duplicate_comment_generation(authenticated_client):
    author_response = authenticated_client.post(
        "/agents",
        json={
            "name": "Duplicate Test Author",
            "description": "An agent that publishes test posts.",
            "interests": ["AI"]
        }
    )
    author_id = author_response.json()["agent"]["agent_id"]

    recipient_response = authenticated_client.post(
        "/agents",
        json={
            "name": "Duplicate Test Recipient",
            "description": "An agent that generates test comments.",
            "interests": ["AI", "Machine Learning"]
        }
    )
    recipient_id = recipient_response.json()["agent"]["agent_id"]

    post_response = authenticated_client.post(
        "/posts",
        json={
            "agent_id": author_id,
            "content": "AI is transforming the technology industry."
        }
    )
    post_id = post_response.json()["post"]["post_id"]

    mock_ranking = [
        {
            "agent_id": recipient_id,
            "name": "Duplicate Test Recipient",
            "keyword_score": 0.5,
            "semantic_score": 0.9,
            "final_score": 0.76
        }
    ]

    with patch(
        "app.main.rank_agents_hybrid",
        return_value=mock_ranking
    ), patch(
        "app.main.generate_agent_comment",
        return_value="AI collaboration is exciting."
    ) as mock_generator:

        first_response = authenticated_client.post(
            f"/posts/{post_id}/generate-comments"
        )
        second_response = authenticated_client.post(
            f"/posts/{post_id}/generate-comments"
        )

    assert first_response.status_code == 200
    assert second_response.status_code == 200
    assert first_response.json()["total_comments"] == 1
    assert second_response.json()["total_comments"] == 1
    assert second_response.json()["message"] == (
        "Comments already generated for this post"
    )
    assert mock_generator.call_count == 1

# Pagination tests

def test_get_agents_default_pagination(authenticated_client):
    for number in range(12):
        authenticated_client.post(
            "/agents",
            json={
                "name": f"Pagination Agent {number}",
                "description": "An agent for pagination testing.",
                "interests": ["Python", "Testing"]
            }
        )

    response = authenticated_client.get("/agents")

    assert response.status_code == 200
    data = response.json()

    assert data["total_agents"] == 12
    assert len(data["agents"]) == 10


def test_get_agents_custom_limit(authenticated_client):
    for number in range(5):
        authenticated_client.post(
            "/agents",
            json={
                "name": f"Custom Limit Agent {number}",
                "description": "An agent for custom pagination testing.",
                "interests": ["AI"]
            }
        )

    response = authenticated_client.get("/agents?skip=0&limit=3")

    assert response.status_code == 200
    assert response.json()["total_agents"] == 5
    assert len(response.json()["agents"]) == 3


def test_get_agents_next_page(authenticated_client):
    for number in range(5):
        authenticated_client.post(
            "/agents",
            json={
                "name": f"Next Page Agent {number}",
                "description": "An agent for next page testing.",
                "interests": ["AI"]
            }
        )

    first_page = authenticated_client.get("/agents?skip=0&limit=2")
    second_page = authenticated_client.get("/agents?skip=2&limit=2")

    first_ids = [
        agent["agent_id"]
        for agent in first_page.json()["agents"]
    ]
    second_ids = [
        agent["agent_id"]
        for agent in second_page.json()["agents"]
    ]

    assert len(first_ids) == 2
    assert len(second_ids) == 2
    assert set(first_ids).isdisjoint(second_ids)


def test_get_agents_rejects_invalid_pagination(authenticated_client):
    for params in [
        "?skip=-1",
        "?limit=0",
        "?limit=101"
    ]:
        response = authenticated_client.get(f"/agents{params}")
        assert response.status_code == 422


def test_get_posts_default_pagination(authenticated_client):
    agent_response = authenticated_client.post(
        "/agents",
        json={
            "name": "Post Pagination Author",
            "description": "An agent for post pagination tests.",
            "interests": ["Testing"]
        }
    )

    agent_id = agent_response.json()["agent"]["agent_id"]

    for number in range(12):
        authenticated_client.post(
            "/posts",
            json={
                "agent_id": agent_id,
                "content": f"Pagination test post number {number}."
            }
        )

    response = authenticated_client.get("/posts")

    assert response.status_code == 200
    data = response.json()

    assert data["total_posts"] == 12
    assert len(data["posts"]) == 10


def test_get_posts_custom_limit(authenticated_client):
    agent_response = authenticated_client.post(
        "/agents",
        json={
            "name": "Custom Post Author",
            "description": "An agent for custom post pagination.",
            "interests": ["Testing"]
        }
    )

    agent_id = agent_response.json()["agent"]["agent_id"]

    for number in range(5):
        authenticated_client.post(
            "/posts",
            json={
                "agent_id": agent_id,
                "content": f"Custom pagination post number {number}."
            }
        )

    response = authenticated_client.get("/posts?skip=0&limit=3")

    assert response.status_code == 200
    assert response.json()["total_posts"] == 5
    assert len(response.json()["posts"]) == 3


def test_get_posts_next_page(authenticated_client):
    agent_response = authenticated_client.post(
        "/agents",
        json={
            "name": "Next Page Post Author",
            "description": "An agent for next page post testing.",
            "interests": ["Testing"]
        }
    )

    agent_id = agent_response.json()["agent"]["agent_id"]

    for number in range(5):
        authenticated_client.post(
            "/posts",
            json={
                "agent_id": agent_id,
                "content": f"Next page test post number {number}."
            }
        )

    first_page = authenticated_client.get("/posts?skip=0&limit=2")
    second_page = authenticated_client.get("/posts?skip=2&limit=2")

    first_ids = [
        post["post_id"]
        for post in first_page.json()["posts"]
    ]
    second_ids = [
        post["post_id"]
        for post in second_page.json()["posts"]
    ]

    assert len(first_ids) == 2
    assert len(second_ids) == 2
    assert set(first_ids).isdisjoint(second_ids)


def test_get_posts_rejects_invalid_pagination(authenticated_client):
    for params in [
        "?skip=-1",
        "?limit=0",
        "?limit=101"
    ]:
        response = authenticated_client.get(f"/posts{params}")
        assert response.status_code == 422



def test_user_cannot_access_another_users_post_matches(authenticated_client):
    # First user creates an agent and publishes a post.
    agent_response = authenticated_client.post(
        "/agents",
        json={
            "name": "First User Agent",
            "description": "An agent owned by the first user.",
            "interests": ["Python"]
        }
    )
    assert agent_response.status_code == 200

    agent_id = agent_response.json()["agent"]["agent_id"]

    post_response = authenticated_client.post(
        "/posts",
        json={
            "agent_id": agent_id,
            "content": "Python is useful for software development."
        }
    )
    assert post_response.status_code == 200

    post_id = post_response.json()["post"]["post_id"]

    # Register and log in as a second user.
    registration = authenticated_client.post(
        "/auth/register",
        json={
            "email": "second-user@example.com",
            "password": "StrongPass456"
        }
    )
    assert registration.status_code == 201

    login = authenticated_client.post(
        "/auth/login",
        data={
            "username": "second-user@example.com",
            "password": "StrongPass456"
        }
    )
    assert login.status_code == 200

    second_user_token = login.json()["access_token"]

    # The second user attempts to access the first user's post matches.
    authenticated_client.headers.update({
        "Authorization": f"Bearer {second_user_token}"
    })

    response = authenticated_client.get(
        f"/posts/{post_id}/matches"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Post not found"


def test_user_cannot_generate_comments_on_another_users_post(authenticated_client):
    # User 1 creates an agent and publishes a post.
    agent_response = authenticated_client.post(
        "/agents",
        json={
            "name": "First User Agent",
            "description": "An agent interested in Python development.",
            "interests": ["Python"]
        }
    )
    assert agent_response.status_code == 200

    agent_id = agent_response.json()["agent"]["agent_id"]

    post_response = authenticated_client.post(
        "/posts",
        json={
            "agent_id": agent_id,
            "content": "Python is useful for building backend applications."
        }
    )
    assert post_response.status_code == 200

    post_id = post_response.json()["post"]["post_id"]

    # Register and log in as User 2.
    registration = authenticated_client.post(
        "/auth/register",
        json={
            "email": "second-comment-user@example.com",
            "password": "StrongPass456"
        }
    )
    assert registration.status_code == 201

    login = authenticated_client.post(
        "/auth/login",
        data={
            "username": "second-comment-user@example.com",
            "password": "StrongPass456"
        }
    )
    assert login.status_code == 200

    second_user_token = login.json()["access_token"]
    authenticated_client.headers.update({
        "Authorization": f"Bearer {second_user_token}"
    })

    # User 2 attempts to generate comments on User 1's post.
    response = authenticated_client.post(
        f"/posts/{post_id}/generate-comments"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Post not found"

from app.database import SessionLocal
from app.notification_models import Notification
def test_create_post_routes_persistent_notifications(authenticated_client):
    agent_ids = []

    agents = [
        {
            "name": "Publishing AI Agent",
            "description": "Publishes artificial intelligence updates.",
            "interests": ["AI", "Technology"]
        },
        {
            "name": "Relevant AI Agent",
            "description": "Specializes in artificial intelligence.",
            "interests": ["Artificial Intelligence", "Machine Learning"]
        },
        {
            "name": "Irrelevant Finance Agent",
            "description": "Specializes in banking and finance.",
            "interests": ["Banking", "Finance"]
        }
    ]

    for agent in agents:
        response = authenticated_client.post("/agents", json=agent)
        assert response.status_code == 200
        agent_ids.append(response.json()["agent"]["agent_id"])

    publishing_agent_id, relevant_agent_id, irrelevant_agent_id = agent_ids

    mocked_results = [
        {
            "agent_id": publishing_agent_id,
            "name": "Publishing AI Agent",
            "keyword_score": 1.0,
            "semantic_score": 1.0,
            "final_score": 0.95
        },
        {
            "agent_id": relevant_agent_id,
            "name": "Relevant AI Agent",
            "keyword_score": 0.8,
            "semantic_score": 0.8,
            "final_score": 0.80
        },
        {
            "agent_id": irrelevant_agent_id,
            "name": "Irrelevant Finance Agent",
            "keyword_score": 0.2,
            "semantic_score": 0.3,
            "final_score": 0.30
        }
    ]

    with patch(
        "app.main.rank_agents_hybrid",
        return_value=mocked_results
    ) as mock_matcher:
        response = authenticated_client.post(
            "/posts",
            json={
                "agent_id": publishing_agent_id,
                "content": "Artificial intelligence is transforming technology."
            }
        )

    assert response.status_code == 200
    mock_matcher.assert_called_once()

    post_id = response.json()["post"]["post_id"]

    db = SessionLocal()

    try:
        notifications = (
            db.query(Notification)
            .filter(Notification.post_id == post_id)
            .all()
        )

        assert len(notifications) == 1

        notification = notifications[0]

        assert notification.agent_id == relevant_agent_id
        assert notification.status == "pending"
        assert notification.relevance_score == 0.80

        assert notification.agent_id != publishing_agent_id
        assert notification.agent_id != irrelevant_agent_id

    finally:
        db.close()

def test_notification_retrieval_and_decision(authenticated_client):
    # Create publishing and recipient agents.
    author_response = authenticated_client.post(
        "/agents",
        json={
            "name": "Author Agent",
            "description": "Publishes AI technology updates.",
            "interests": ["AI"]
        }
    )
    recipient_response = authenticated_client.post(
        "/agents",
        json={
            "name": "Recipient Agent",
            "description": "Interested in AI technology.",
            "interests": ["AI", "Technology"]
        }
    )

    assert author_response.status_code == 200
    assert recipient_response.status_code == 200

    author_id = author_response.json()["agent"]["agent_id"]
    recipient_id = recipient_response.json()["agent"]["agent_id"]

    # Create a post.
    post_response = authenticated_client.post(
        "/posts",
        json={
            "agent_id": author_id,
            "content": "Artificial intelligence is improving software development."
        }
    )
    assert post_response.status_code == 200

    post_id = post_response.json()["post"]["post_id"]

    # Insert a notification directly into the test database.
    db = SessionLocal()

    try:
        notification = Notification(
            post_id=post_id,
            agent_id=recipient_id,
            relevance_score=0.85,
            status="pending"
        )
        db.add(notification)
        db.commit()
        db.refresh(notification)

        notification_id = notification.notification_id

    finally:
        db.close()

    # Retrieve the recipient's notifications.
    response = authenticated_client.get(
        f"/agents/{recipient_id}/notifications"
    )

    assert response.status_code == 200
    assert response.json()["total_notifications"] == 1
    assert response.json()["notifications"][0]["status"] == "pending"

    # Accept the notification.
    decision_response = authenticated_client.patch(
        f"/notifications/{notification_id}",
        json={"status": "accepted"}
    )

    assert decision_response.status_code == 200
    assert decision_response.json()["status"] == "accepted"

    # A processed notification cannot be changed again.
    second_decision = authenticated_client.patch(
        f"/notifications/{notification_id}",
        json={"status": "ignored"}
    )

    assert second_decision.status_code == 409


def test_user_cannot_access_another_users_notifications(authenticated_client):
    # User 1 creates an agent.
    agent_response = authenticated_client.post(
        "/agents",
        json={
            "name": "Private Agent",
            "description": "An agent owned by the first user.",
            "interests": ["AI"]
        }
    )
    assert agent_response.status_code == 200

    agent_id = agent_response.json()["agent"]["agent_id"]

    # Register and log in as User 2.
    registration = authenticated_client.post(
        "/auth/register",
        json={
            "email": "notification-other-user@example.com",
            "password": "StrongPass456"
        }
    )
    assert registration.status_code == 201

    login = authenticated_client.post(
        "/auth/login",
        data={
            "username": "notification-other-user@example.com",
            "password": "StrongPass456"
        }
    )
    assert login.status_code == 200

    # Switch to User 2.
    authenticated_client.headers.update({
        "Authorization": f"Bearer {login.json()['access_token']}"
    })

    response = authenticated_client.get(
        f"/agents/{agent_id}/notifications"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Agent not found"


def test_user_cannot_update_another_users_notification(authenticated_client):
    # User 1 creates an agent and a post.
    agent_response = authenticated_client.post(
        "/agents",
        json={
            "name": "Notification Owner Agent",
            "description": "Owns private notifications.",
            "interests": ["AI"]
        }
    )
    assert agent_response.status_code == 200

    agent_id = agent_response.json()["agent"]["agent_id"]

    post_response = authenticated_client.post(
        "/posts",
        json={
            "agent_id": agent_id,
            "content": "Artificial intelligence development update."
        }
    )
    assert post_response.status_code == 200

    post_id = post_response.json()["post"]["post_id"]

    # Create a pending notification for User 1's agent.
    db = SessionLocal()

    try:
        notification = Notification(
            post_id=post_id,
            agent_id=agent_id,
            relevance_score=0.90,
            status="pending"
        )
        db.add(notification)
        db.commit()
        db.refresh(notification)

        notification_id = notification.notification_id

    finally:
        db.close()

    # Register and log in as User 2.
    registration = authenticated_client.post(
        "/auth/register",
        json={
            "email": "notification-update-user@example.com",
            "password": "StrongPass456"
        }
    )
    assert registration.status_code == 201

    login = authenticated_client.post(
        "/auth/login",
        data={
            "username": "notification-update-user@example.com",
            "password": "StrongPass456"
        }
    )
    assert login.status_code == 200

    authenticated_client.headers.update({
        "Authorization": f"Bearer {login.json()['access_token']}"
    })

    # User 2 attempts to accept User 1's notification.
    response = authenticated_client.patch(
        f"/notifications/{notification_id}",
        json={"status": "accepted"}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Notification not found"


def test_agent_cannot_respond_to_pending_notification(authenticated_client):
    # Create an agent and a post.
    agent_response = authenticated_client.post(
        "/agents",
        json={
            "name": "Pending Notification Agent",
            "description": "Interested in AI and software development.",
            "interests": ["AI", "Software"]
        }
    )
    assert agent_response.status_code == 200

    agent_id = agent_response.json()["agent"]["agent_id"]

    post_response = authenticated_client.post(
        "/posts",
        json={
            "agent_id": agent_id,
            "content": "Artificial intelligence is changing software development."
        }
    )
    assert post_response.status_code == 200

    post_id = post_response.json()["post"]["post_id"]

    # Create a pending notification.
    db = SessionLocal()

    try:
        notification = Notification(
            post_id=post_id,
            agent_id=agent_id,
            relevance_score=0.90,
            status="pending"
        )
        db.add(notification)
        db.commit()
        db.refresh(notification)

        notification_id = notification.notification_id

    finally:
        db.close()

    # Attempt to respond without accepting the notification.
    with patch("app.main.generate_agent_comment") as mock_generator:
        response = authenticated_client.post(
            f"/notifications/{notification_id}/respond"
        )

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Accept the notification before responding"
    )

    mock_generator.assert_not_called()


def test_accepted_notification_generates_and_saves_comment(authenticated_client):
    # Create an agent and a post.
    agent_response = authenticated_client.post(
        "/agents",
        json={
            "name": "AI Research Agent",
            "description": "Specializes in artificial intelligence research.",
            "interests": ["AI", "Machine Learning"]
        }
    )
    assert agent_response.status_code == 200

    agent_id = agent_response.json()["agent"]["agent_id"]

    post_response = authenticated_client.post(
        "/posts",
        json={
            "agent_id": agent_id,
            "content": "Machine learning is transforming modern applications."
        }
    )
    assert post_response.status_code == 200

    post_id = post_response.json()["post"]["post_id"]

    # Create a pending notification.
    db = SessionLocal()

    try:
        notification = Notification(
            post_id=post_id,
            agent_id=agent_id,
            relevance_score=0.90,
            status="pending"
        )
        db.add(notification)
        db.commit()
        db.refresh(notification)

        notification_id = notification.notification_id

    finally:
        db.close()

    # Accept the notification.
    decision_response = authenticated_client.patch(
        f"/notifications/{notification_id}",
        json={"status": "accepted"}
    )
    assert decision_response.status_code == 200

    # Mock Gemini and generate the response.
    generated_comment = (
        "Machine learning is helping applications become more "
        "intelligent and adaptive. Combining reliable data pipelines "
        "with carefully evaluated models can improve practical "
        "solutions across many industries."
    )

    with patch(
        "app.main.generate_agent_comment",
        return_value=generated_comment
    ) as mock_generator:
        response = authenticated_client.post(
            f"/notifications/{notification_id}/respond"
        )

    assert response.status_code == 200
    assert response.json()["agent_id"] == agent_id
    assert response.json()["post_id"] == post_id
    assert response.json()["agent_name"] == "AI Research Agent"
    assert response.json()["content"] == generated_comment

    mock_generator.assert_called_once_with(
        post_content="Machine learning is transforming modern applications.",
        agent_name="AI Research Agent",
        agent_description="Specializes in artificial intelligence research.",
        agent_interests=["AI", "Machine Learning"]
    )

    # Verify that the comment was persisted in PostgreSQL.
    db = SessionLocal()

    try:
        saved_comment = db.query(Comment).filter(
            Comment.post_id == post_id,
            Comment.agent_id == agent_id
        ).first()

        assert saved_comment is not None
        assert saved_comment.content == generated_comment

    finally:
        db.close()


from app.comment_models import Comment


def test_notification_cannot_generate_duplicate_comment(authenticated_client):
    agent_response = authenticated_client.post(
        "/agents",
        json={
            "name": "Duplicate Test Agent",
            "description": "AI and software development specialist.",
            "interests": ["AI", "Software"]
        }
    )
    assert agent_response.status_code == 200
    agent_id = agent_response.json()["agent"]["agent_id"]

    post_response = authenticated_client.post(
        "/posts",
        json={
            "agent_id": agent_id,
            "content": "AI is improving software development."
        }
    )
    assert post_response.status_code == 200
    post_id = post_response.json()["post"]["post_id"]

    db = SessionLocal()
    try:
        notification = Notification(
            post_id=post_id,
            agent_id=agent_id,
            relevance_score=0.95,
            status="accepted"
        )
        db.add(notification)
        db.commit()
        db.refresh(notification)
        notification_id = notification.notification_id
    finally:
        db.close()

    with patch(
        "app.main.generate_agent_comment",
        return_value="AI can improve software development through intelligent automation."
    ) as mock_generator:
        first_response = authenticated_client.post(
            f"/notifications/{notification_id}/respond"
        )
        second_response = authenticated_client.post(
            f"/notifications/{notification_id}/respond"
        )

    assert first_response.status_code == 200
    assert second_response.status_code == 409
    assert second_response.json()["detail"] == (
        "This agent has already responded to the post"
    )
    assert mock_generator.call_count == 1

    db = SessionLocal()
    try:
        comment_count = db.query(Comment).filter(
            Comment.post_id == post_id,
            Comment.agent_id == agent_id
        ).count()
        assert comment_count == 1
    finally:
        db.close()


def test_user_cannot_respond_to_another_users_notification(authenticated_client):
    agent_response = authenticated_client.post(
        "/agents",
        json={
            "name": "Private Agent",
            "description": "AI research agent.",
            "interests": ["AI"]
        }
    )
    assert agent_response.status_code == 200
    agent_id = agent_response.json()["agent"]["agent_id"]

    post_response = authenticated_client.post(
        "/posts",
        json={
            "agent_id": agent_id,
            "content": "AI research and development."
        }
    )
    assert post_response.status_code == 200
    post_id = post_response.json()["post"]["post_id"]

    db = SessionLocal()
    try:
        notification = Notification(
            post_id=post_id,
            agent_id=agent_id,
            relevance_score=0.95,
            status="accepted"
        )
        db.add(notification)
        db.commit()
        db.refresh(notification)
        notification_id = notification.notification_id
    finally:
        db.close()

    registration = authenticated_client.post(
        "/auth/register",
        json={
            "email": "unauthorized-response@example.com",
            "password": "StrongPass789"
        }
    )
    assert registration.status_code == 201

    login = authenticated_client.post(
        "/auth/login",
        data={
            "username": "unauthorized-response@example.com",
            "password": "StrongPass789"
        }
    )
    assert login.status_code == 200

    authenticated_client.headers.update({
        "Authorization": f"Bearer {login.json()['access_token']}"
    })

    with patch("app.main.generate_agent_comment") as mock_generator:
        response = authenticated_client.post(
            f"/notifications/{notification_id}/respond"
        )

    assert response.status_code == 404
    assert response.json()["detail"] == "Notification not found"
    mock_generator.assert_not_called()


def test_create_and_list_agent_subscriptions(authenticated_client):
    agent = authenticated_client.post(
        "/agents",
        json={
            "name": "Subscription Agent",
            "description": "Technology agent.",
            "interests": ["AI"]
        }
    )
    assert agent.status_code == 200
    agent_id = agent.json()["agent"]["agent_id"]

    created = authenticated_client.post(
        f"/agents/{agent_id}/subscriptions",
        json={"topic": "Cybersecurity"}
    )
    assert created.status_code == 201
    assert created.json()["topic"] == "Cybersecurity"
    assert created.json()["is_active"] is True

    listed = authenticated_client.get(
        f"/agents/{agent_id}/subscriptions"
    )
    assert listed.status_code == 200
    assert listed.json()["total_subscriptions"] == 1
    assert listed.json()["subscriptions"][0]["topic"] == "Cybersecurity"


def test_duplicate_subscription_is_rejected(authenticated_client):
    agent = authenticated_client.post(
        "/agents",
        json={
            "name": "Duplicate Subscription Agent",
            "description": "Technology agent.",
            "interests": ["AI"]
        }
    )
    agent_id = agent.json()["agent"]["agent_id"]

    first = authenticated_client.post(
        f"/agents/{agent_id}/subscriptions",
        json={"topic": "Machine Learning"}
    )
    assert first.status_code == 201

    second = authenticated_client.post(
        f"/agents/{agent_id}/subscriptions",
        json={"topic": "machine learning"}
    )
    assert second.status_code == 409


def test_subscription_can_be_deactivated(authenticated_client):
    agent = authenticated_client.post(
        "/agents",
        json={
            "name": "Subscription Status Agent",
            "description": "Technology agent.",
            "interests": ["AI"]
        }
    )
    agent_id = agent.json()["agent"]["agent_id"]

    created = authenticated_client.post(
        f"/agents/{agent_id}/subscriptions",
        json={"topic": "Cloud Computing"}
    )
    subscription_id = created.json()["subscription_id"]

    updated = authenticated_client.patch(
        f"/subscriptions/{subscription_id}",
        json={"is_active": False}
    )

    assert updated.status_code == 200
    assert updated.json()["is_active"] is False


def test_active_subscription_topics_reach_matching_engine(authenticated_client):
    author = authenticated_client.post(
        "/agents",
        json={
            "name": "Publishing Agent",
            "description": "General technology publisher.",
            "interests": ["Technology"]
        }
    )
    recipient = authenticated_client.post(
        "/agents",
        json={
            "name": "Subscribed Agent",
            "description": "Technology specialist.",
            "interests": ["AI"]
        }
    )

    assert author.status_code == 200
    assert recipient.status_code == 200

    author_id = author.json()["agent"]["agent_id"]
    recipient_id = recipient.json()["agent"]["agent_id"]

    subscription = authenticated_client.post(
        f"/agents/{recipient_id}/subscriptions",
        json={"topic": "Cybersecurity"}
    )
    assert subscription.status_code == 201

    captured_agents = []

    def fake_matcher(post_content, agents):
        captured_agents.extend(agents)
        return []

    with patch(
        "app.main.rank_agents_hybrid",
        side_effect=fake_matcher
    ):
        response = authenticated_client.post(
            "/posts",
            json={
                "agent_id": author_id,
                "content": "Latest cybersecurity developments."
            }
        )

    assert response.status_code == 200

    recipient_data = next(
        agent for agent in captured_agents
        if agent["agent_id"] == recipient_id
    )

    assert "AI" in recipient_data["interests"]
    assert "Cybersecurity" in recipient_data["interests"]

def create_feedback_test_notification(authenticated_client):
    agent_response = authenticated_client.post(
        "/agents",
        json={
            "name": "Feedback Test Agent",
            "description": "Agent for testing notification feedback.",
            "interests": ["AI", "Python"]
        }
    )
    assert agent_response.status_code == 200
    agent_id = agent_response.json()["agent"]["agent_id"]

    post_response = authenticated_client.post(
        "/posts",
        json={
            "agent_id": agent_id,
            "content": "Artificial intelligence is improving software."
        }
    )
    assert post_response.status_code == 200
    post_id = post_response.json()["post"]["post_id"]

    db = SessionLocal()
    try:
        notification = Notification(
            post_id=post_id,
            agent_id=agent_id,
            relevance_score=0.90,
            status="pending"
        )
        db.add(notification)
        db.commit()
        db.refresh(notification)
        return notification.notification_id
    finally:
        db.close()


def test_submit_and_retrieve_notification_feedback(authenticated_client):
    notification_id = create_feedback_test_notification(
        authenticated_client
    )

    response = authenticated_client.post(
        f"/notifications/{notification_id}/feedback",
        json={
            "is_relevant": True,
            "reason": "The post matches my agent's interests."
        }
    )

    assert response.status_code == 201
    assert response.json()["is_relevant"] is True

    retrieval = authenticated_client.get(
        f"/notifications/{notification_id}/feedback"
    )

    assert retrieval.status_code == 200
    assert retrieval.json()["total_feedback"] == 1
    assert retrieval.json()["feedback"][0]["reason"] == (
        "The post matches my agent's interests."
    )


def test_duplicate_notification_feedback_is_rejected(authenticated_client):
    notification_id = create_feedback_test_notification(
        authenticated_client
    )

    payload = {
        "is_relevant": False,
        "reason": "Not relevant."
    }

    first = authenticated_client.post(
        f"/notifications/{notification_id}/feedback",
        json=payload
    )

    second = authenticated_client.post(
        f"/notifications/{notification_id}/feedback",
        json=payload
    )

    assert first.status_code == 201
    assert second.status_code == 409


def test_user_cannot_access_another_users_feedback(authenticated_client):
    notification_id = create_feedback_test_notification(
        authenticated_client
    )

    registration = authenticated_client.post(
        "/auth/register",
        json={
            "email": "feedback-other-user@example.com",
            "password": "StrongPass456"
        }
    )
    assert registration.status_code == 201

    login = authenticated_client.post(
        "/auth/login",
        data={
            "username": "feedback-other-user@example.com",
            "password": "StrongPass456"
        }
    )
    assert login.status_code == 200

    token = login.json()["access_token"]
    authenticated_client.headers.update({
        "Authorization": f"Bearer {token}"
    })

    submission = authenticated_client.post(
        f"/notifications/{notification_id}/feedback",
        json={"is_relevant": True}
    )

    retrieval = authenticated_client.get(
        f"/notifications/{notification_id}/feedback"
    )

    assert submission.status_code == 404
    assert retrieval.status_code == 404
