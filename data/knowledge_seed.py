GITLAB_KNOWLEDGE_BASE = [
    {"id":"SRC-STYLE-001","category":"style_guide","title":"GitLab Pajamas Technical Writing Style Guide","content":"Use active voice, present tense, and second-person ('you'). Use 'merge request' instead of 'pull request', 'project' instead of 'repository', and include prerequisites before numbered steps."},
    {"id":"SRC-STYLE-002","category":"style_guide","title":"GitLab Release Post Standards","content":"Release notes should lead with customer value and link to official documentation. State tier availability and deployment model only when supported by the relevant release or documentation source."},
    {"id":"SRC-DOC-101","category":"existing_docs","title":"GitLab CI/CD YAML Keyword Reference","content":"GitLab CI/CD pipelines are configured in .gitlab-ci.yml. The YAML reference documents keywords such as stages, rules, needs, artifacts, cache, environment, and parallel:matrix.","source_url":"https://docs.gitlab.com/ci/yaml/"},
    {
        "id":"SRC-DOC-103","category":"technical_reference","title":"GitLab CI/CD caching: per-cache fallback keys",
        "content":"Each cache entry supports up to five fallback keys. Fallback keys are searched in order until a cache is found. If no cache is found, the job runs without using a cache. Current documentation lists Free, Premium, and Ultimate tiers and GitLab.com, GitLab Self-Managed, and GitLab Dedicated offerings.",
        "source_url":"https://docs.gitlab.com/ci/caching/","source_snapshot_date":"2026-12-12",
        "verified_claims":[
            "Each cache entry supports up to five fallback keys.",
            "Fallback keys are searched in order until a cache is found. If no cache is found, the job runs without using a cache.",
            "The current GitLab CI/CD caching documentation lists Free, Premium, and Ultimate tiers and GitLab.com, GitLab Self-Managed, and GitLab Dedicated offerings."
        ],
        "code_example":"test-job:\n  stage: build\n  cache:\n    - key: cache-$CI_COMMIT_REF_SLUG\n      fallback_keys:\n        - cache-$CI_DEFAULT_BRANCH\n        - cache-default\n      paths:\n        - vendor/ruby\n  script:\n    - bundle config set --local path 'vendor/ruby'\n    - bundle install\n    - echo Run tests..."
    },
    {
        "id":"SRC-REL-160","category":"release_reference","title":"GitLab 16.0 release notes: per-cache fallback cache keys",
        "content":"GitLab 16.0 introduced per-cache fallback cache keys. The release note states that up to five fallback keys can be configured for each job cache and describes the offering as GitLab Self-Managed.",
        "source_url":"https://docs.gitlab.com/releases/16/gitlab-16-0-released/","source_snapshot_date":"2026-12-12",
        "verified_claims":[
            "GitLab 16.0 introduced per-cache fallback cache keys.",
            "The GitLab 16.0 release note describes the offering as GitLab Self-Managed.",
            "The GitLab 16.0 release note states that up to five fallback keys can be configured for each job cache."
        ]
    },
    {"id":"SRC-DOC-102","category":"existing_docs","title":"GitLab REST API v4 Authentication & Rate Limits","content":"GitLab REST API v4 endpoints are prefixed with /api/v4. Authentication and rate-limit details must be checked against the exact endpoint documentation.","source_url":"https://docs.gitlab.com/api/rest/"}
]

DEMO_SCENARIOS = [
    {
        "id":"scenario-release-note",
        "label":"1. Release Note: Per-cache fallback keys in GitLab CI/CD 16.0",
        "title":"Per-cache fallback keys in GitLab CI/CD 16.0",
        "content_type":"release_notes","audience":"DevOps Engineers & Platform Teams",
        "product_area":"Verify:Pipeline Execution","target_channel":"https://gitlab.com",
        "expected_length":"short (300-450 words)","owner":"pm-verify@gitlab.com",
        "review_owner":"staff-eng-ci@gitlab.com",
        "source_links":["https://docs.gitlab.com/ci/caching/","https://docs.gitlab.com/releases/16/gitlab-16-0-released/"],
        "raw_inputs":"Prepare a concise release note using only the attached official source references. Focus on the introduction of per-cache fallback keys, their ordered fallback behavior, and the documented maximum of five keys. Do not add claims about matrix-specific support, Runner version prerequisites, breaking changes, or later feature releases."
    },
    {
        "id":"scenario-api-ref","label":"2. API Reference: Merge Request Approval Rules Endpoint",
        "title":"POST /projects/:id/merge_requests/:merge_request_iid/approval_state_overrides",
        "content_type":"api_reference","audience":"Backend & Security Developers",
        "product_area":"Create:Code Review","target_channel":"https://gitlab.com",
        "expected_length":"medium (500-700 words)","owner":"api-docs@gitlab.com",
        "review_owner":"principal-sec@gitlab.com","source_links":["https://gitlab.com"],
        "raw_inputs":"Endpoint: POST /api/v4/projects/:id/merge_requests/:merge_request_iid/approval_state_overrides. Auth: Maintainer with api scope. Body: rule_id (int, required), justification (string, required), expires_in_minutes (int, optional, default 60). Response 201 Created."
    },
    {
        "id":"scenario-tech-docs","label":"3. Technical Docs: Configuring OIDC Workload Identity for Runners",
        "title":"Configure OIDC Workload Identity Federation for GitLab Runners",
        "content_type":"technical_docs","audience":"Cloud Infrastructure Admins",
        "product_area":"Verify:Runner Fleet","target_channel":"https://gitlab.com",
        "expected_length":"long (800-1100 words)","owner":"runner-docs@gitlab.com",
        "review_owner":"runner-tech-lead@gitlab.com","source_links":["https://gitlab.com"],
        "raw_inputs":"Feature: Secretless cloud auth from GitLab Runner to AWS STS using id_tokens. Prerequisites: GitLab 17.0+, GitLab Runner 17.0+, external cloud IAM OIDC provider configured. Do not store static AWS_SECRET_ACCESS_KEY variables."
    },
    {
        "id":"scenario-dev-blog","label":"4. Developer Blog: How GitLab Cut Monorepo CI Latency by 42%",
        "title":"Inside Our Pipeline Architecture: Cutting Monorepo CI Latency by 42%",
        "content_type":"developer_blog","audience":"Software Engineers & DevOps Practitioners",
        "product_area":"Engineering Productivity","target_channel":"https://gitlab.com",
        "expected_length":"medium (700-950 words)","owner":"devrel-lead@gitlab.com",
        "review_owner":"distinguished-eng@gitlab.com","source_links":["https://gitlab.com"],
        "raw_inputs":"GitLab core monorepo runs 90,000+ CI jobs/day. Combined predictive test selection, DAG needs: graph flattening, and autoscaling Runner pools. Median MR pipeline duration dropped from 65 min to 37.7 min (42% reduction)."
    }
]
