import asyncio
import json

from starlette.requests import Request

from app.main import app
from app.error_handlers import unexpected_exception_handler


def test_unexpected_exception_returns_generic_500():
    scope = {
        "type": "http",
        "method": "GET",
        "path": "/test",
        "headers": [],
        "query_string": b"",
        "server": ("testserver", 80),
        "client": ("testclient", 50000),
        "scheme": "http",
        "http_version": "1.1"
    }

    request = Request(scope)

    exc = RuntimeError("Sensitive database connection details")

    response = asyncio.run(
        unexpected_exception_handler(request, exc)
    )

    body = json.loads(response.body)

    assert response.status_code == 500
    assert body["error"] == "Internal Server Error"
    assert "unexpected error occurred" in body["message"]
    assert "Sensitive database connection details" not in str(body)


def test_global_exception_handler_is_registered():
    assert app.exception_handlers[Exception] is unexpected_exception_handler
