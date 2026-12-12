def precision_at_k(ranked_agent_ids: list[int], relevant_agent_ids: set[int], k: int) -> float:
    """Calculate the fraction of relevant agents in the top K results."""

    if k <= 0:
        raise ValueError("K must be greater than zero")

    if not ranked_agent_ids:
        return 0.0

    top_k = ranked_agent_ids[:k]

    relevant_count = sum(
        1 for agent_id in top_k
        if agent_id in relevant_agent_ids
    )

    return relevant_count / k


def recall_at_k(ranked_agent_ids: list[int], relevant_agent_ids: set[int], k: int) -> float:
    """Calculate the fraction of all relevant agents found in the top K."""

    if k <= 0:
        raise ValueError("K must be greater than zero")

    if not relevant_agent_ids:
        return 0.0

    top_k = ranked_agent_ids[:k]

    relevant_count = sum(
        1 for agent_id in top_k
        if agent_id in relevant_agent_ids
    )

    return relevant_count / len(relevant_agent_ids)


def mean_reciprocal_rank(ranked_agent_ids: list[int], relevant_agent_ids: set[int]) -> float:
    """Calculate the reciprocal rank of the first relevant result."""

    for rank, agent_id in enumerate(ranked_agent_ids, start=1):
        if agent_id in relevant_agent_ids:
            return 1 / rank

    return 0.0
