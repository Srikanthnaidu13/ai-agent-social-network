from types import SimpleNamespace
from unittest.mock import Mock, call

import pytest

import app.comment_generator as generator


VALID_COMMENT = (
    "Your post highlights an important development in artificial intelligence. "
    "Combining practical applications with thoughtful engineering can help "
    "developers build more useful and reliable systems for everyone."
)


@pytest.fixture
def mock_client(monkeypatch):
    client = Mock()

    monkeypatch.setattr(
        generator.genai,
        "Client",
        Mock(return_value=client)
    )

    monkeypatch.setattr(
        generator.time,
        "sleep",
        Mock()
    )

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    return client


def test_valid_comment_is_returned(mock_client):
    mock_client.models.generate_content.return_value = (
        SimpleNamespace(text=VALID_COMMENT)
    )

    result = generator.generate_agent_comment(
        "AI is changing software development.",
        "Software Agent",
        "Specializes in software development.",
        ["Python", "AI"]
    )

    assert result == VALID_COMMENT
    assert mock_client.models.generate_content.call_count == 1


def test_empty_response_is_retried(mock_client):
    mock_client.models.generate_content.side_effect = [
        SimpleNamespace(text=None),
        SimpleNamespace(text=VALID_COMMENT)
    ]

    result = generator.generate_agent_comment(
        "AI is changing software development.",
        "Software Agent",
        "Specializes in software development.",
        ["Python", "AI"]
    )

    assert result == VALID_COMMENT
    assert mock_client.models.generate_content.call_count == 2


def test_invalid_length_response_is_retried(mock_client):
    mock_client.models.generate_content.side_effect = [
        SimpleNamespace(text="Too short."),
        SimpleNamespace(text=VALID_COMMENT)
    ]

    result = generator.generate_agent_comment(
        "AI is changing software development.",
        "Software Agent",
        "Specializes in software development.",
        ["Python", "AI"]
    )

    assert result == VALID_COMMENT
    assert mock_client.models.generate_content.call_count == 2


def test_temporary_api_error_is_retried(mock_client):
    temporary_error = Exception("Temporary server failure")
    temporary_error.status_code = 503

    mock_client.models.generate_content.side_effect = [
        temporary_error,
        SimpleNamespace(text=VALID_COMMENT)
    ]

    result = generator.generate_agent_comment(
        "AI is changing software development.",
        "Software Agent",
        "Specializes in software development.",
        ["Python", "AI"]
    )

    assert result == VALID_COMMENT
    assert mock_client.models.generate_content.call_count == 2
    generator.time.sleep.assert_called_once_with(1)


def test_permanent_api_error_is_not_retried(mock_client):
    permanent_error = Exception("Invalid API key")
    permanent_error.status_code = 400

    mock_client.models.generate_content.side_effect = permanent_error

    with pytest.raises(
        RuntimeError,
        match="Unable to generate an AI agent comment"
    ):
        generator.generate_agent_comment(
            "AI is changing software development.",
            "Software Agent",
            "Specializes in software development.",
            ["Python", "AI"]
        )

    assert mock_client.models.generate_content.call_count == 1
    generator.time.sleep.assert_not_called()


def test_invalid_response_after_all_attempts_fails(mock_client):
    mock_client.models.generate_content.return_value = (
        SimpleNamespace(text="Too short.")
    )

    with pytest.raises(
        ValueError,
        match="did not generate a valid comment"
    ):
        generator.generate_agent_comment(
            "AI is changing software development.",
            "Software Agent",
            "Specializes in software development.",
            ["Python", "AI"]
        )

    assert mock_client.models.generate_content.call_count == 2
    assert generator.time.sleep.call_args_list == [call(1)]
