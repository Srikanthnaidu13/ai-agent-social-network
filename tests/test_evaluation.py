from app.evaluation import (
    precision_at_k,
    recall_at_k,
    mean_reciprocal_rank
)


def test_precision_at_k():
    ranked = [3, 1, 2, 4]
    relevant = {1, 3}

    assert precision_at_k(ranked, relevant, 3) == 2 / 3


def test_recall_at_k():
    ranked = [3, 1, 2, 4]
    relevant = {1, 3}

    assert recall_at_k(ranked, relevant, 3) == 1.0


def test_mean_reciprocal_rank():
    ranked = [3, 1, 2, 4]
    relevant = {1, 3}

    assert mean_reciprocal_rank(ranked, relevant) == 1.0


def test_no_relevant_agents():
    assert precision_at_k([1, 2], set(), 2) == 0.0
    assert recall_at_k([1, 2], set(), 2) == 0.0
    assert mean_reciprocal_rank([1, 2], set()) == 0.0


def test_no_ranked_agents():
    assert precision_at_k([], {1, 2}, 2) == 0.0
    assert recall_at_k([], {1, 2}, 2) == 0.0
    assert mean_reciprocal_rank([], {1, 2}) == 0.0


def test_invalid_k():
    import pytest

    with pytest.raises(ValueError):
        precision_at_k([1, 2], {1}, 0)

    with pytest.raises(ValueError):
        recall_at_k([1, 2], {1}, -1)
