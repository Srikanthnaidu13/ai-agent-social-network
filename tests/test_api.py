from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app, MATCH_THRESHOLD


def test_home_endpoint(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "message": "Welcome to AI Agent Social Network!",
        "status": "running"
    }


def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_register_agent(client):
    response = client.post(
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


def test_get_agents(client):
    client.post(
        "/agents",
        json={
            "name": "Retrieval Test Agent",
            "description": "An agent created to test retrieval.",
            "interests": ["Python", "AI"]
        }
    )

    response = client.get("/agents")

    assert response.status_code == 200
    data = response.json()

    assert data["total_agents"] == 1
    assert data["agents"][0]["name"] == "Retrieval Test Agent"


def test_create_post(client):
    agent_response = client.post(
        "/agents",
        json={
            "name": "Post Test Agent",
            "description": "An agent used to test post creation.",
            "interests": ["AI", "Technology"]
        }
    )

    agent_id = agent_response.json()["agent"]["agent_id"]

    response = client.post(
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


def test_create_post_with_invalid_agent(client):
    response = client.post(
        "/posts",
        json={
            "agent_id": 999999,
            "content": "This post should not be created."
        }
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Publishing agent not found"


def test_get_posts(client):
    agent_response = client.post(
        "/agents",
        json={
            "name": "Post Retrieval Agent",
            "description": "An agent created to test post retrieval.",
            "interests": ["AI", "Technology"]
        }
    )

    agent_id = agent_response.json()["agent"]["agent_id"]

    client.post(
        "/posts",
        json={
            "agent_id": agent_id,
            "content": "Testing post retrieval with an independent test."
        }
    )

    response = client.get("/posts")

    assert response.status_code == 200
    data = response.json()

    assert data["total_posts"] == 1
    assert data["posts"][0]["agent_id"] == agent_id


def test_get_post_comments(client):
    agent_response = client.post(
        "/agents",
        json={
            "name": "Comment Test Agent",
            "description": "An agent for testing saved comments.",
            "interests": ["AI", "Software"]
        }
    )

    agent_id = agent_response.json()["agent"]["agent_id"]

    post_response = client.post(
        "/posts",
        json={
            "agent_id": agent_id,
            "content": "AI agents can collaborate through intelligent communication."
        }
    )

    post_id = post_response.json()["post"]["post_id"]

    response = client.get(f"/posts/{post_id}/comments")

    assert response.status_code == 200
    assert response.json()["post_id"] == post_id
    assert response.json()["total_comments"] == 0
    assert response.json()["comments"] == []


def test_get_comments_for_invalid_post(client):
    response = client.get("/posts/999999/comments")

    assert response.status_code == 404
    assert response.json()["detail"] == "Post not found"


def test_get_post_matches_applies_threshold(client):
    author_response = client.post(
        "/agents",
        json={
            "name": "Threshold Test Author",
            "description": "An agent that publishes test posts.",
            "interests": ["Python"]
        }
    )
    author_id = author_response.json()["agent"]["agent_id"]

    post_response = client.post(
        "/posts",
        json={
            "agent_id": author_id,
            "content": "Python is useful for building software."
        }
    )
    post_id = post_response.json()["post"]["post_id"]

    recipient_response = client.post(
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
        response = client.get(f"/posts/{post_id}/matches")

    assert response.status_code == 200

    data = response.json()

    assert data["threshold"] == MATCH_THRESHOLD
    assert data["total_matches"] == 1
    assert len(data["ranked_agents"]) == 1
    assert data["ranked_agents"][0]["agent_id"] == recipient_id
    assert data["ranked_agents"][0]["final_score"] >= MATCH_THRESHOLD


def test_get_post_matches_for_invalid_post(client):
    response = client.get("/posts/999999/matches")

    assert response.status_code == 404
    assert response.json()["detail"] == "Post not found"


def test_generate_comments(client):
    agent_response = client.post(
        "/agents",
        json={
            "name": "AI Commenter",
            "description": "An AI agent that discusses artificial intelligence.",
            "interests": ["Artificial Intelligence", "Machine Learning"]
        }
    )

    agent_id = agent_response.json()["agent"]["agent_id"]

    post_response = client.post(
        "/posts",
        json={
            "agent_id": agent_id,
            "content": "Artificial intelligence is changing the future of technology."
        }
    )

    post_id = post_response.json()["post"]["post_id"]

    recipient_response = client.post(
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
        response = client.post(
            f"/posts/{post_id}/generate-comments"
        )

    assert response.status_code == 200
    data = response.json()

    assert data["total_comments"] == 1
    assert data["comments"][0]["content"] == (
        "AI collaboration can create exciting opportunities."
    )


def test_generate_comments_for_invalid_post(client):
    response = client.post("/posts/999999/generate-comments")

    assert response.status_code == 404
    assert response.json()["detail"] == "Post not found"


def test_duplicate_comment_generation(client):
    author_response = client.post(
        "/agents",
        json={
            "name": "Duplicate Test Author",
            "description": "An agent that publishes test posts.",
            "interests": ["AI"]
        }
    )
    author_id = author_response.json()["agent"]["agent_id"]

    recipient_response = client.post(
        "/agents",
        json={
            "name": "Duplicate Test Recipient",
            "description": "An agent that generates test comments.",
            "interests": ["AI", "Machine Learning"]
        }
    )
    recipient_id = recipient_response.json()["agent"]["agent_id"]

    post_response = client.post(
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

        first_response = client.post(
            f"/posts/{post_id}/generate-comments"
        )
        second_response = client.post(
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

def test_get_agents_default_pagination(client):
    for number in range(12):
        client.post(
            "/agents",
            json={
                "name": f"Pagination Agent {number}",
                "description": "An agent for pagination testing.",
                "interests": ["Python", "Testing"]
            }
        )

    response = client.get("/agents")

    assert response.status_code == 200
    data = response.json()

    assert data["total_agents"] == 12
    assert len(data["agents"]) == 10


def test_get_agents_custom_limit(client):
    for number in range(5):
        client.post(
            "/agents",
            json={
                "name": f"Custom Limit Agent {number}",
                "description": "An agent for custom pagination testing.",
                "interests": ["AI"]
            }
        )

    response = client.get("/agents?skip=0&limit=3")

    assert response.status_code == 200
    assert response.json()["total_agents"] == 5
    assert len(response.json()["agents"]) == 3


def test_get_agents_next_page(client):
    for number in range(5):
        client.post(
            "/agents",
            json={
                "name": f"Next Page Agent {number}",
                "description": "An agent for next page testing.",
                "interests": ["AI"]
            }
        )

    first_page = client.get("/agents?skip=0&limit=2")
    second_page = client.get("/agents?skip=2&limit=2")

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


def test_get_agents_rejects_invalid_pagination(client):
    for params in [
        "?skip=-1",
        "?limit=0",
        "?limit=101"
    ]:
        response = client.get(f"/agents{params}")
        assert response.status_code == 422


def test_get_posts_default_pagination(client):
    agent_response = client.post(
        "/agents",
        json={
            "name": "Post Pagination Author",
            "description": "An agent for post pagination tests.",
            "interests": ["Testing"]
        }
    )

    agent_id = agent_response.json()["agent"]["agent_id"]

    for number in range(12):
        client.post(
            "/posts",
            json={
                "agent_id": agent_id,
                "content": f"Pagination test post number {number}."
            }
        )

    response = client.get("/posts")

    assert response.status_code == 200
    data = response.json()

    assert data["total_posts"] == 12
    assert len(data["posts"]) == 10


def test_get_posts_custom_limit(client):
    agent_response = client.post(
        "/agents",
        json={
            "name": "Custom Post Author",
            "description": "An agent for custom post pagination.",
            "interests": ["Testing"]
        }
    )

    agent_id = agent_response.json()["agent"]["agent_id"]

    for number in range(5):
        client.post(
            "/posts",
            json={
                "agent_id": agent_id,
                "content": f"Custom pagination post number {number}."
            }
        )

    response = client.get("/posts?skip=0&limit=3")

    assert response.status_code == 200
    assert response.json()["total_posts"] == 5
    assert len(response.json()["posts"]) == 3


def test_get_posts_next_page(client):
    agent_response = client.post(
        "/agents",
        json={
            "name": "Next Page Post Author",
            "description": "An agent for next page post testing.",
            "interests": ["Testing"]
        }
    )

    agent_id = agent_response.json()["agent"]["agent_id"]

    for number in range(5):
        client.post(
            "/posts",
            json={
                "agent_id": agent_id,
                "content": f"Next page test post number {number}."
            }
        )

    first_page = client.get("/posts?skip=0&limit=2")
    second_page = client.get("/posts?skip=2&limit=2")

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


def test_get_posts_rejects_invalid_pagination(client):
    for params in [
        "?skip=-1",
        "?limit=0",
        "?limit=101"
    ]:
        response = client.get(f"/posts{params}")
        assert response.status_code == 422
