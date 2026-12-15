import pytest

from ai.source_fetcher import _is_allowed_official_url, fetch_official_sources


def test_source_fetch_is_disabled_by_default(monkeypatch):
    monkeypatch.delenv("ENABLE_LIVE_SOURCE_FETCH", raising=False)
    assert fetch_official_sources(["https://docs.gitlab.com/ci/caching/"]) == []


@pytest.mark.parametrize("url", [
    "http://docs.gitlab.com/ci/caching/",
    "https://docs.gitlab.com.evil.example/ci/caching/",
    "https://gitlab.com/attacker/project",
    "https://user:pass@docs.gitlab.com/ci/caching/",
    "https://docs.gitlab.com:8443/ci/caching/",
])
def test_rejects_non_official_or_unsafe_urls(url):
    assert not _is_allowed_official_url(url)


@pytest.mark.parametrize("url", [
    "https://docs.gitlab.com/ci/caching/",
    "https://gitlab.com/gitlab-org/gitlab/-/merge_requests/123",
])
def test_accepts_allowlisted_gitlab_sources(url):
    assert _is_allowed_official_url(url)


def test_fetch_returns_only_unverified_candidates_when_enabled(monkeypatch):
    monkeypatch.setenv("ENABLE_LIVE_SOURCE_FETCH", "true")
    # Invalid hosts are filtered before any network request is attempted.
    assert fetch_official_sources(["https://example.com/page"]) == []
