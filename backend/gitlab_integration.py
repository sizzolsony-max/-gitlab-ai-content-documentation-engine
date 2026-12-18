"""Read-only GitLab project context integration.

Public GitLab projects work without credentials. For private projects, configure
GITLAB_TOKEN on the backend (never in the browser).
"""
import os
from typing import Any, Dict, List
from urllib.parse import quote, urlparse\nfrom datetime import datetime, timezone

import httpx


class GitLabIntegrationError(Exception):
    """Safe, user-displayable GitLab integration error."""


def _gitlab_base_url() -> str:
    return os.getenv("GITLAB_URL", "https://gitlab.com").rstrip("/")


def extract_gitlab_project_urls(source_links: List[str]) -> List[str]:
    """Keep only project URLs hosted on the configured GitLab instance."""
    base = urlparse(_gitlab_base_url())
    ignored = {"users", "groups", "explore", "dashboard", "help", "admin", "api", "snippets"}
    projects: List[str] = []
    for value in source_links or []:
        if not isinstance(value, str):
            continue
        parsed = urlparse(value.strip())
        if parsed.scheme != "https" or parsed.hostname != base.hostname:
            continue
        path = parsed.path.strip("/")
        if "/-/" in path:
            path = path.split("/-/", 1)[0]
        if path.endswith(".git"):
            path = path[:-4]
        parts = [part for part in path.split("/") if part]
        if len(parts) < 2 or parts[0].lower() in ignored:
            continue
        clean_url = f"{base.scheme}://{base.netloc}/{path}"
        if clean_url not in projects:
            projects.append(clean_url)
    return projects[:3]


def fetch_gitlab_project_context(project_url: str) -> Dict[str, Any]:
    """Fetch project metadata, recent commits and merge requests (read-only)."""
    base_url = _gitlab_base_url()
    base = urlparse(base_url)
    parsed = urlparse(project_url)
    if parsed.scheme != "https" or parsed.hostname != base.hostname:
        raise GitLabIntegrationError("GitLab project URL must use the configured GitLab host over HTTPS.")

    project_path = parsed.path.strip("/")
    if project_path.endswith(".git"):
        project_path = project_path[:-4]
    if len(project_path.split("/")) < 2:
        raise GitLabIntegrationError("Enter a GitLab project URL, including its namespace and project name.")

    headers = {"Accept": "application/json"}
    token = os.getenv("GITLAB_TOKEN", "").strip()
    if token:
        headers["PRIVATE-TOKEN"] = token

    api_root = f"{base_url}/api/v4"
    encoded_path = quote(project_path, safe="")
    try:
        with httpx.Client(timeout=httpx.Timeout(12.0, connect=5.0), headers=headers, follow_redirects=False) as client:
            project_response = client.get(f"{api_root}/projects/{encoded_path}")
            if project_response.status_code == 404:
                raise GitLabIntegrationError(
                    "GitLab project was not found or is private. Check the URL and configure GITLAB_TOKEN on the backend for private projects."
                )
            if project_response.status_code in (401, 403):
                raise GitLabIntegrationError(
                    "GitLab denied access. Check the backend GITLAB_TOKEN and its project read permissions."
                )
            project_response.raise_for_status()
            project = project_response.json()
            project_id = project["id"]

            commits_response = client.get(
                f"{api_root}/projects/{project_id}/repository/commits",
                params={"per_page": 8, "with_stats": "false"},
            )
            commits_response.raise_for_status()
            commits = commits_response.json()

            mrs_response = client.get(
                f"{api_root}/projects/{project_id}/merge_requests",
                params={"state": "all", "order_by": "updated_at", "sort": "desc", "per_page": 8},
            )
            mrs_response.raise_for_status()
            merge_requests = mrs_response.json()

    except GitLabIntegrationError:
        raise
    except httpx.TimeoutException as exc:
        raise GitLabIntegrationError("GitLab API request timed out. Try again in a moment.") from exc
    except httpx.HTTPStatusError as exc:
        raise GitLabIntegrationError(
            f"GitLab API returned HTTP {exc.response.status_code}. Check project visibility and token permissions."
        ) from exc
    except (httpx.HTTPError, ValueError, KeyError) as exc:
        raise GitLabIntegrationError("Could not read this GitLab project. Check the URL and try again.") from exc

    return {
        "project": {
            "id": project_id,
            "name": project.get("name"),
            "path_with_namespace": project.get("path_with_namespace"),
            "web_url": project.get("web_url", project_url),
            "description": project.get("description"),
            "default_branch": project.get("default_branch"),
            "visibility": project.get("visibility"),
            "last_activity_at": project.get("last_activity_at"),
        },
        "commits": [
            {
                "short_id": item.get("short_id"),
                "title": item.get("title"),
                "author_name": item.get("author_name"),
                "authored_date": item.get("authored_date"),
                "web_url": item.get("web_url"),
            }
            for item in commits
        ],
        "merge_requests": [
            {
                "iid": item.get("iid"),
                "title": item.get("title"),
                "state": item.get("state"),
                "updated_at": item.get("updated_at"),
                "source_branch": item.get("source_branch"),
                "target_branch": item.get("target_branch"),
                "web_url": item.get("web_url"),
            }
            for item in merge_requests
        ],
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "evidence_note": "Commit messages and merge request titles are contributor-written activity metadata, not independently verified technical specifications.",
    }
