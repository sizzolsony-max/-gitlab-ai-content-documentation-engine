GITLAB_KNOWLEDGE_BASE = [
    {
        "id": "SRC-STYLE-001",
        "category": "style_guide",
        "title": "GitLab Pajamas Technical Writing Style Guide",
        "content": "Use active voice, present tense, and second-person ('you'). Use 'merge request' instead of 'pull request', 'project' instead of 'repository', and include prerequisites before numbered steps."
    },
    {
        "id": "SRC-STYLE-002",
        "category": "style_guide",
        "title": "GitLab Release Post Standards",
        "content": "Release notes must state GitLab tier availability (Free, Premium, Ultimate) and deployment model (GitLab.com, Self-Managed). Lead with customer value and link to official docs."
    },
    {
        "id": "SRC-DOC-101",
        "category": "existing_docs",
        "title": "GitLab CI/CD YAML Keyword Reference (.gitlab-ci.yml)",
        "content": "Pipelines are configured in .gitlab-ci.yml at the project root. Keywords include stages, rules, needs, artifacts, cache, and environment. GitLab Runner 17.0+ supports OIDC workload identity federation."
    },
    {
        "id": "SRC-DOC-102",
        "category": "existing_docs",
        "title": "GitLab REST API v4 Authentication & Rate Limits",
        "content": "All GitLab REST API v4 endpoints are prefixed with /api/v4. Authenticate via PRIVATE-TOKEN header or Bearer token. Rate limit is 2,000 requests per minute."
    }
]

DEMO_SCENARIOS = [
    {
        "id": "scenario-release-note",
        "label": "1. Release Note: Dynamic CI/CD Pipeline Matrix Caching",
        "title": "Accelerated Matrix Build Caching in GitLab CI/CD 17.8",
        "content_type": "release_notes",
        "audience": "DevOps Engineers & Platform Teams",
        "product_area": "Verify:Pipeline Execution",
        "target_channel": "https://gitlab.com",
        "expected_length": "short (300-450 words)",
        "owner": "pm-verify@gitlab.com",
        "review_owner": "staff-eng-ci@gitlab.com",
        "source_links": ["https://gitlab.com"],
        "raw_inputs": "MR !148920: Added cache:fallback_keys support for parallel:matrix jobs in .gitlab-ci.yml. Available on GitLab Premium and Ultimate (GitLab.com and Self-Managed). Up to 5 fallback keys supported. No breaking changes. Requires GitLab Runner 17.8+."
    },
    {
        "id": "scenario-api-ref",
        "label": "2. API Reference: Merge Request Approval Rules Endpoint",
        "title": "POST /projects/:id/merge_requests/:merge_request_iid/approval_state_overrides",
        "content_type": "api_reference",
        "audience": "Backend & Security Developers",
        "product_area": "Create:Code Review",
        "target_channel": "https://gitlab.com",
        "expected_length": "medium (500-700 words)",
        "owner": "api-docs@gitlab.com",
        "review_owner": "principal-sec@gitlab.com",
        "source_links": ["https://gitlab.com"],
        "raw_inputs": "Endpoint: POST /api/v4/projects/:id/merge_requests/:merge_request_iid/approval_state_overrides. Auth: Maintainer with api scope. Body: rule_id (int, required), justification (string, required), expires_in_minutes (int, optional, default 60). Response 201 Created."
    },
    {
        "id": "scenario-tech-docs",
        "label": "3. Technical Docs: Configuring OIDC Workload Identity for Runners",
        "title": "Configure OIDC Workload Identity Federation for GitLab Runners",
        "content_type": "technical_docs",
        "audience": "Cloud Infrastructure Admins",
        "product_area": "Verify:Runner Fleet",
        "target_channel": "https://gitlab.com",
        "expected_length": "long (800-1100 words)",
        "owner": "runner-docs@gitlab.com",
        "review_owner": "runner-tech-lead@gitlab.com",
        "source_links": ["https://gitlab.com"],
        "raw_inputs": "Feature: Secretless cloud auth from GitLab Runner to AWS STS using id_tokens. Prerequisites: GitLab 17.0+, GitLab Runner 17.0+, external cloud IAM OIDC provider configured. Do not store static AWS_SECRET_ACCESS_KEY variables."
    },
    {
        "id": "scenario-dev-blog",
        "label": "4. Developer Blog: How GitLab Cut Monorepo CI Latency by 42%",
        "title": "Inside Our Pipeline Architecture: Cutting Monorepo CI Latency by 42%",
        "content_type": "developer_blog",
        "audience": "Software Engineers & DevOps Practitioners",
        "product_area": "Engineering Productivity",
        "target_channel": "https://gitlab.com",
        "expected_length": "medium (700-950 words)",
        "owner": "devrel-lead@gitlab.com",
        "review_owner": "distinguished-eng@gitlab.com",
        "source_links": ["https://gitlab.com"],
        "raw_inputs": "GitLab core monorepo runs 90,000+ CI jobs/day. Combined predictive test selection, DAG needs: graph flattening, and autoscaling Runner pools. Median MR pipeline duration dropped from 65 min to 37.7 min (42% reduction)."
    }
]
