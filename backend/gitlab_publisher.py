"""Optional GitLab branch, commit, and merge-request publishing integration."""
from __future__ import annotations

import os
import re
import uuid
from typing import Any, Dict
from urllib.parse import quote

import httpx


class GitLabPublishingError(RuntimeError):
    """Raised when the configured GitLab publishing workflow cannot complete."""


def create_documentation_merge_request(
    *,
    title: str,
    markdown: str,
    target_path: str,
    job_id: str,
) -> Dict[str, Any]:
    token = os.getenv("GITLAB_TOKEN", "").strip()
    project_id = os.getenv("GITLAB_PROJECT_ID", "").strip()
    if not token or not project_id:
        raise GitLabPublishingError(
            "GitLab publishing is not configured. Set GITLAB_TOKEN and GITLAB_PROJECT_ID on the backend."
        )

    api_base = os.getenv("GITLAB_API_URL", "https://gitlab.com/api/v4").rstrip("/")
    target_branch = os.getenv("GITLAB_TARGET_BRANCH", "main").strip()
    if not api_base.startswith("https://"):
        raise GitLabPublishingError("GITLAB_API_URL must use HTTPS.")
    if not target_branch:
        raise GitLabPublishingError("GITLAB_TARGET_BRANCH cannot be empty.")
    if not target_path.startswith("doc/") or ".." in target_path.split("/"):
        raise GitLabPublishingError("The generated documentation path is not allowed.")

    encoded_project = quote(project_id, safe="")
    encoded_path = quote(target_path, safe="")
    slug = re.sub(r"[^a-z0-9-]+", "-", title.lower()).strip("-")[:48] or "documentation"
    safe_job = re.sub(r"[^a-zA-Z0-9-]+", "-", job_id).strip("-").lower()
    source_branch = f"docs/ai-{slug}-{safe_job}-{uuid.uuid4().hex[:6]}"

    headers = {"PRIVATE-TOKEN": token}
    timeout = httpx.Timeout(25.0, connect=8.0)
    with httpx.Client(base_url=api_base, headers=headers, timeout=timeout, follow_redirects=False) as client:
        project_response = client.get(f"/projects/{encoded_project}")
        if project_response.status_code != 200:
            raise GitLabPublishingError(
                f"GitLab project lookup failed ({project_response.status_code}). Check project ID and token access."
            )

        branch_response = client.post(
            f"/projects/{encoded_project}/repository/branches",
            data={"branch": source_branch, "ref": target_branch},
        )
        if branch_response.status_code not in (200, 201):
            raise GitLabPublishingError(
                f"Could not create a documentation branch ({branch_response.status_code}). Check target branch and repository permissions."
            )

        existing = client.get(
            f"/projects/{encoded_project}/repository/files/{encoded_path}",
            params={"ref": target_branch},
        )
        action = "update" if existing.status_code == 200 else "create"
        if existing.status_code not in (200, 404):
            raise GitLabPublishingError(
                f"Could not inspect the target documentation file ({existing.status_code})."
            )

        commit_response = client.post(
            f"/projects/{encoded_project}/repository/commits",
            json={
                "branch": source_branch,
                "commit_message": f"Docs: {title}",
                "actions": [{
                    "action": action,
                    "file_path": target_path,
                    "content": markdown,
                }],
            },
        )
        if commit_response.status_code not in (200, 201):
            raise GitLabPublishingError(
                f"GitLab rejected the documentation commit ({commit_response.status_code})."
            )

        mr_response = client.post(
            f"/projects/{encoded_project}/merge_requests",
            data={
                "source_branch": source_branch,
                "target_branch": target_branch,
                "title": f"Docs: {title}",
                "description": (
                    "This documentation change was prepared by the GitLab AI Content & "
                    "Documentation Engine. Please complete technical and editorial review "
                    "before merging. The application does not merge this request automatically."
                ),
                "remove_source_branch": "true",
            },
        )
        if mr_response.status_code not in (200, 201):
            raise GitLabPublishingError(
                f"The branch and commit were created, but GitLab could not create the merge request ({mr_response.status_code}). Check the project merge-request permissions."
            )

        mr = mr_response.json()
        return {
            "status": "merge_request_created",
            "project": project_id,
            "source_branch": source_branch,
            "target_branch": target_branch,
            "target_path": target_path,
            "commit_sha": (commit_response.json() or {}).get("id"),
            "merge_request_iid": mr.get("iid"),
            "merge_request_url": mr.get("web_url"),
            "merge_request_state": mr.get("state"),
        }
