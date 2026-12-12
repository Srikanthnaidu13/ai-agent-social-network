from types import SimpleNamespace
from unittest.mock import Mock, call

import pytest

import app.semantic as semantic


def test_gemini_retry_succeeds(monkeypatch):
    mock_client = Mock()

    success_response = SimpleNamespace(
        embeddings=[
            SimpleNamespace(values=[0.1, 0.2, 0.3])
        ]
    )

    temporary_error = Exception("Temporary server failure")
    temporary_error.status_code = 503

    mock_client.models.embed_content.side_effect = [
        temporary_error,
        success_response
    ]

    monkeypatch.setattr(
        semantic.time,
        "sleep",
        Mock()
    )

    result = semantic.embed_with_retries(
        mock_client,
        ["Python programming"]
    )

    assert result == success_response
    assert mock_client.models.embed_content.call_count == 2
    assert semantic.time.sleep.call_args_list == [
        call(1)
    ]


def test_gemini_retry_exhausted(monkeypatch):
    mock_client = Mock()

    rate_limit_error = Exception("Rate limit exceeded")
    rate_limit_error.status_code = 429

    mock_client.models.embed_content.side_effect = rate_limit_error

    mock_sleep = Mock()
    monkeypatch.setattr(
        semantic.time,
        "sleep",
        mock_sleep
    )

    with pytest.raises(Exception, match="Rate limit exceeded"):
        semantic.embed_with_retries(
            mock_client,
            ["Artificial intelligence"]
        )

    assert mock_client.models.embed_content.call_count == 4

    assert mock_sleep.call_args_list == [
        call(1),
        call(2),
        call(4)
    ]


def test_permanent_error_is_not_retried(monkeypatch):
    mock_client = Mock()

    permanent_error = Exception("Invalid API key")
    permanent_error.status_code = 400

    mock_client.models.embed_content.side_effect = permanent_error

    mock_sleep = Mock()
    monkeypatch.setattr(
        semantic.time,
        "sleep",
        mock_sleep
    )

    with pytest.raises(Exception, match="Invalid API key"):
        semantic.embed_with_retries(
            mock_client,
            ["Machine learning"]
        )

    assert mock_client.models.embed_content.call_count == 1
    mock_sleep.assert_not_called()
