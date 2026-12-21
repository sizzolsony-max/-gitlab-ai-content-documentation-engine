"""Tests for the read-only GitLab project context integration."""
import pytest

from backend import gitlab_integration as integration


def test_extracts_only_configured_gitlab_project_urls(monkeypatch):
    monkeypatch.setenv("GITLAB_URL", "https://gitlab.com")
    urls = integration.extract_gitlab_project_urls([
        "https://gitlab.com/group/project",
        "https://gitlab.com/group/project/-/merge_requests/12",
        "http://gitlab.com/group/insecure",
        "https://example.com/group/project",
        "https://gitlab.com/groups/group",
    ])
    assert urls == ["https://gitlab.com/group/project"]


def test_rejects_non_configured_host_before_network_call(monkeypatch):
    monkeypatch.setenv("GITLAB_URL", "https://gitlab.com")
    with pytest.raises(integration.GitLabIntegrationError, match="configured GitLab host"):
        integration.fetch_gitlab_project_context("https://example.com/group/project")


def test_rejects_project_url_without_namespace(monkeypatch):
    monkeypatch.setenv("GITLAB_URL", "https://gitlab.com")
    with pytest.raises(integration.GitLabIntegrationError, match="namespace and project"):
        integration.fetch_gitlab_project_context("https://gitlab.com/project")


def test_fetches_project_commits_and_merge_requests(monkeypatch):
    monkeypatch.setenv("GITLAB_URL", "https://gitlab.com")
    monkeypatch.delenv("GITLAB_TOKEN", raising=False)

    class FakeResponse:
        def __init__(self, payload):
            self.payload = payload
            self.status_code = 200

        def raise_for_status(self):
            return None

        def json(self):
            return self.payload

    class FakeClient:
        def __init__(self, *args, **kwargs):
            self.calls = []

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, url, params=None):
            self.calls.append((url, params))
            if "/repository/commits" in url:
                return FakeResponse([{
                    "short_id": "abc123",
                    "title": "Improve cache fallback",
                    "author_name": "Contributor",
                    "authored_date": "2026-12-01T10:00:00Z",
                    "web_url": "https://gitlab.com/group/project/-/commit/abc123",
                }])
            if "/merge_requests" in url:
                return FakeResponse([{
                    "iid": 7,
                    "title": "Document cache behavior",
                    "state": "opened",
                    "updated_at": "2026-12-02T10:00:00Z",
                    "source_branch": "docs",
                    "target_branch": "main",
                    "web_url": "https://gitlab.com/group/project/-/merge_requests/7",
                }])
            return FakeResponse({
                "id": 42,
                "name": "Project",
                "path_with_namespace": "group/project",
                "web_url": "https://gitlab.com/group/project",
                "default_branch": "main",
                "visibility": "public",
            })

    monkeypatch.setattr(integration.httpx, "Client", FakeClient)
    result = integration.fetch_gitlab_project_context("https://gitlab.com/group/project")

    assert result["project"]["id"] == 42
    assert result["commits"][0]["short_id"] == "abc123"
    assert result["merge_requests"][0]["iid"] == 7
    assert "not independently verified" in result["evidence_note"]


def test_private_or_missing_project_returns_actionable_error(monkeypatch):
    monkeypatch.setenv("GITLAB_URL", "https://gitlab.com")

    class FakeResponse:
        status_code = 404

        def raise_for_status(self):
            import httpx
            request = httpx.Request("GET", "https://gitlab.com/api/v4/projects/group%2Fprivate")
            response = httpx.Response(404, request=request)
            raise httpx.HTTPStatusError("not found", request=request, response=response)

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, *args, **kwargs):
            return FakeResponse()

    monkeypatch.setattr(integration.httpx, "Client", FakeClient)
    with pytest.raises(integration.GitLabIntegrationError, match="not found or is private"):
        integration.fetch_gitlab_project_context("https://gitlab.com/group/private")
