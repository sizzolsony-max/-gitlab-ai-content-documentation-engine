from backend.main import app


def test_cors_does_not_allow_wildcard_or_credentials():
    cors = next(
        middleware for middleware in app.user_middleware
        if middleware.cls.__name__ == "CORSMiddleware"
    )
    assert "*" not in cors.options["allow_origins"]
    assert cors.options["allow_credentials"] is False
    assert "https://gitlab-ai-content-documentation-eng-henna.vercel.app" in cors.options["allow_origins"]
