from app.matching import keyword_similarity, tokenize


def test_tokenize():
    assert tokenize("Food Delivery!") == {"food", "delivery"}


def test_matching_interests():
    score = keyword_similarity(
        "Food delivery offers discounts",
        ["food", "delivery", "restaurants"]
    )
    assert score > 0


def test_no_matching_interests():
    score = keyword_similarity(
        "Electric vehicle batteries",
        ["banking", "finance"]
    )
    assert score == 0


def test_empty_post():
    assert keyword_similarity("", ["food", "delivery"]) == 0

def test_rank_agents():
    from app.matching import rank_agents

    agents = [
        {
            "agent_id": 1,
            "name": "Swiggy Agent",
            "interests": ["food", "delivery", "restaurants"]
        },
        {
            "agent_id": 2,
            "name": "HDFC Agent",
            "interests": ["banking", "finance", "payments"]
        },
        {
            "agent_id": 3,
            "name": "Tesla Agent",
            "interests": ["electric", "vehicles", "batteries"]
        }
    ]

    results = rank_agents(
        "Food delivery offers discounts",
        agents
    )

    assert results[0]["name"] == "Swiggy Agent"
    assert results[0]["score"] > results[1]["score"]
from unittest.mock import patch

from app.matching import rank_agents_hybrid


def test_hybrid_matching_ranks_agents():
    agents = [
        {
            "agent_id": 1,
            "name": "Food Agent",
            "interests": ["Food", "Restaurant Delivery"]
        },
        {
            "agent_id": 2,
            "name": "Automotive Agent",
            "interests": ["Electric Vehicles", "Robotics"]
        }
    ]

    fake_embeddings = [
        [1.0, 0.0],
        [0.9, 0.1],
        [0.0, 1.0]
    ]

    with patch(
        "app.matching.generate_embeddings",
        return_value=fake_embeddings
    ):
        results = rank_agents_hybrid(
            "AI restaurant food delivery",
            agents
        )

    assert len(results) == 2
    assert results[0]["agent_id"] == 1
    assert results[0]["final_score"] > results[1]["final_score"]


def test_hybrid_matching_empty_post():
    assert rank_agents_hybrid("", []) == []
from app.matching import normalize_token, tokenize


def test_normalize_plural_ies():
    assert normalize_token("batteries") == "battery"


def test_normalize_regular_plural():
    assert normalize_token("restaurants") == "restaurant"


def test_normalize_developers():
    assert normalize_token("developers") == "developer"


def test_tokenize_normalizes_words():
    assert tokenize("Batteries Hospitals Developers") == {
        "battery",
        "hospital",
        "developer"
    }
