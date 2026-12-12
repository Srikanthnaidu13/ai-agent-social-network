from app.semantic import generate_embeddings, cosine_similarity
import re


def tokenize(text: str) -> set[str]:
    """Convert text into a set of lowercase words."""
    return set(re.findall(r"\b[a-z0-9]+\b", text.lower()))


def keyword_similarity(post: str, interests: list[str]) -> float:
    """Calculate Jaccard similarity between a post and agent interests."""
    post_words = tokenize(post)
    interest_words = tokenize(" ".join(interests))

    if not post_words or not interest_words:
        return 0.0

    common_words = post_words.intersection(interest_words)
    all_words = post_words.union(interest_words)

    return len(common_words) / len(all_words)


def rank_agents(post: str, agents: list[dict]) -> list[dict]:
    """Rank agents by keyword relevance to a post."""
    results = []

    for agent in agents:
        score = keyword_similarity(post, agent["interests"])

        results.append({
            "agent_id": agent["agent_id"],
            "name": agent["name"],
            "score": round(score, 3)
        })

    return sorted(results, key=lambda item: item["score"], reverse=True)


def rank_agents_hybrid(post: str, agents: list[dict]) -> list[dict]:
    """Rank agents using both keyword and semantic similarity."""

    if not post.strip() or not agents:
        return []

    agent_texts = [
        " ".join(agent["interests"])
        for agent in agents
    ]

    embeddings = generate_embeddings([post] + agent_texts)
    post_embedding = embeddings[0]

    results = []

    for index, agent in enumerate(agents):
        keyword_score = keyword_similarity(post, agent["interests"])

        semantic_score = cosine_similarity(
            post_embedding,
            embeddings[index + 1]
        )

        final_score = (0.35 * keyword_score) + (0.65 * semantic_score)

        results.append({
            "agent_id": agent["agent_id"],
            "name": agent["name"],
            "keyword_score": round(keyword_score, 3),
            "semantic_score": round(semantic_score, 3),
            "final_score": round(final_score, 3)
        })

    return sorted(
        results,
        key=lambda item: item["final_score"],
        reverse=True
    )
