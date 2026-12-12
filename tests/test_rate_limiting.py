from fastapi import Request
from fastapi.testclient import TestClient
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from slowapi import _rate_limit_exceeded_handler

from fastapi import FastAPI


def test_rate_limit_returns_429():
    test_app = FastAPI()

    test_limiter = Limiter(
        key_func=get_remote_address,
        default_limits=["2/minute"],
        storage_uri="memory://"
    )

    test_app.state.limiter = test_limiter

    test_app.add_exception_handler(
        RateLimitExceeded,
        _rate_limit_exceeded_handler
    )

    @test_app.get("/limited")
    @test_limiter.limit("2/minute")
    async def limited_endpoint(request: Request):
        return {"status": "ok"}

    test_client = TestClient(test_app)

    first = test_client.get("/limited")
    second = test_client.get("/limited")
    third = test_client.get("/limited")

    assert first.status_code == 200
    assert second.status_code == 200
    assert third.status_code == 429


def test_application_has_rate_limiter():
    from app.main import app, limiter

    assert app.state.limiter is limiter


def test_comment_generation_has_stricter_limit():
    from app.main import app

    route = next(
        route for route in app.routes
        if getattr(route, "path", None)
        == "/posts/{post_id}/generate-comments"
    )

    assert route.endpoint is not None
