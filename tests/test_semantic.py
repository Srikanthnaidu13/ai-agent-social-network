import pytest

from app.semantic import cosine_similarity


def test_identical_vectors():
    assert cosine_similarity([1, 2, 3], [1, 2, 3]) == pytest.approx(1.0)


def test_opposite_vectors():
    assert cosine_similarity([1, 0], [-1, 0]) == pytest.approx(-1.0)


def test_orthogonal_vectors():
    assert cosine_similarity([1, 0], [0, 1]) == pytest.approx(0.0)


def test_zero_vector():
    assert cosine_similarity([0, 0], [1, 2]) == 0.0


def test_different_vector_dimensions():
    with pytest.raises(ValueError):
        cosine_similarity([1, 2], [1, 2, 3])
