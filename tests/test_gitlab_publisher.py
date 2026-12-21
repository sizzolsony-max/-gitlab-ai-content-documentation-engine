import pytest

from backend.gitlab_publisher import (
    GitLabPublishingError,
    create_documentation_merge_request,
)


class FakeResponse:
    def __init__(self, status_code, payload=None):
        self.status_code = status_code
        self._payload = payload or {}

    def json(self):
        return self._payload


class FakeClient:
    calls = []

    def __init__(self, **kwargs):
        self.kwargs = kwargs
        FakeClient.calls = []

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def get(self, path, params=None):
        FakeClient.calls.append(("GET", path, params))
        if path.endswith("/repository/files/doc%2Fguides%2Fexample.md"):
            return FakeResponse(404)
        return FakeResponse(200, {"id": 1})

    def post(self, path, data=None, json=None):
        FakeClient.calls.append(("POST", path, data or json))
        if path.endswith("/repository/branches"):
            return FakeResponse(201)
        if path.endswith("/repository/commits"):
            return FakeResponse(201, {"id": "commit-sha"})
        if path.endswith("/merge_requests"):
            return FakeResponse(201, {"iid": 42, "web_url": "https://gitlab.com/group/project/-/merge_requests/42", "state": "opened"})
        raise AssertionError(f"Unexpected POST path: {path}")


def test_gitlab_publisher_requires_backend_credentials(monkeypatch):
    monkeypatch.delenv("GITLAB_TOKEN", raising=False)
    monkeypatch.delenv("GITLAB_PROJECT_ID", raising=False)
    with pytest.raises(GitLabPublishingError, match="not configured"):
        create_documentation_merge_request(
            title="Example",
            markdown="# Example",
            target_path="doc/guides/example.md",
            job_id="JOB-123",
        )


def test_gitlab_publisher_creates_branch_commit_and_merge_request(monkeypatch):
    monkeypatch.setenv("GITLAB_TOKEN", "test-token")
    monkeypatch.setenv("GITLAB_PROJECT_ID", "group/project")
    monkeypatch.setenv("GITLAB_TARGET_BRANCH", "main")
    monkeypatch.setattr("httpx.Client", FakeClient)

    result = create_documentation_merge_request(
        title="Example guide",
        markdown="# Example guide\n",
        target_path="doc/guides/example.md",
        job_id="JOB-123",
    )

    assert result["status"] == "merge_request_created"
    assert result["merge_request_iid"] == 42
    assert result["commit_sha"] == "commit-sha"
    assert any(call[1].endswith("/repository/branches") for call in FakeClient.calls)
    assert any(call[1].endswith("/repository/commits") for call in FakeClient.calls)
    assert any(call[1].endswith("/merge_requests") for call in FakeClient.calls)


def test_gitlab_publisher_rejects_path_traversal(monkeypatch):
    monkeypatch.setenv("GITLAB_TOKEN", "test-token")
    monkeypatch.setenv("GITLAB_PROJECT_ID", "group/project")
    with pytest.raises(GitLabPublishingError, match="path is not allowed"):
        create_documentation_merge_request(
            title="Unsafe",
            markdown="# Unsafe",
            target_path="doc/../README.md",
            job_id="JOB-123",
        )
