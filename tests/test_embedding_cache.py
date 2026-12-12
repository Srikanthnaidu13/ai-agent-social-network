from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import app.semantic as semantic


@pytest.fixture(autouse=True)
def reset_embedding_cache():
    semantic.clear_embedding_cache()
    yield
    semantic.clear_embedding_cache()


def test_repeated_text_uses_cached_embedding(monkeypatch):
    mock_client = Mock()

    mock_client.models.embed_content.return_value = (
        SimpleNamespace(
            embeddings=[
                SimpleNamespace(values=[0.1, 0.2, 0.3])
            ]
        )
    )

    monkeypatch.setattr(
        semantic.genai,
        "Client",
        Mock(return_value=mock_client)
    )

    first_result = semantic.generate_embeddings(["Python programming"])
    second_result = semantic.generate_embeddings(["Python programming"])

    assert first_result == second_result

    # Gemini should be called only once.
    assert mock_client.models.embed_content.call_count == 1


def test_duplicate_text_is_embedded_only_once(monkeypatch):
    mock_client = Mock()

    mock_client.models.embed_content.return_value = (
        SimpleNamespace(
            embeddings=[
                SimpleNamespace(values=[0.4, 0.5, 0.6])
            ]
        )
    )

    monkeypatch.setattr(
        semantic.genai,
        "Client",
        Mock(return_value=mock_client)
    )

    results = semantic.generate_embeddings([
        "Artificial intelligence",
        "Artificial intelligence"
    ])

    assert len(results) == 2
    assert results[0] == results[1]

    # Duplicate input should produce just one API request entry.
    assert mock_client.models.embed_content.call_count == 1

    actual_texts = mock_client.models.embed_content.call_args.kwargs["contents"]
    assert actual_texts == ["Artificial intelligence"]


def test_empty_input_does_not_call_gemini(monkeypatch):
    mock_client = Mock()

    monkeypatch.setattr(
        semantic.genai,
        "Client",
        Mock(return_value=mock_client)
    )

    results = semantic.generate_embeddings([])

    assert results == []
    mock_client.models.embed_content.assert_not_called()
