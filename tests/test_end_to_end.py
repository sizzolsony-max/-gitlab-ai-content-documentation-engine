from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_health_and_knowledge_endpoints():
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"

    kb = client.get("/api/knowledge")
    assert kb.status_code == 200
    assert len(kb.json()["demo_scenarios"]) >= 4

def test_end_to_end_workflow_and_governance_gate(monkeypatch):
    monkeypatch.delenv("GITLAB_TOKEN", raising=False)
    monkeypatch.delenv("GITLAB_PROJECT_ID", raising=False)
    create_res = client.post("/api/content-jobs", json={
        "title": "Test CI/CD Cache Fallback Keys",
        "content_type": "release_notes",
        "audience": "DevOps Engineers",
        "product_area": "Verify:Pipeline Execution",
        "target_channel": "https://gitlab.com",
        "owner": "pm@gitlab.com",
        "review_owner": "reviewer@gitlab.com",
        "raw_inputs": "MR !999: Added cache:fallback_keys on GitLab Premium and Ultimate."
    })
    assert create_res.status_code == 200
    job_id = create_res.json()["id"]

    ctx_res = client.post("/api/context-pack", json={"job_id": job_id})
    assert ctx_res.status_code == 200
    assert ctx_res.json()["context_pack"]["source_confidence"] <= 0.5
    assert any("not been independently checked" in gap for gap in ctx_res.json()["context_pack"]["identified_gaps"])

    wf_res = client.post("/api/agent-workflow/run", json={"job_id": job_id})
    assert wf_res.status_code == 200
    data = wf_res.json()
    assert data["status"] == "in_review"
    assert len(data["current_draft"]["stage_logs"]) == 5

    # Selective refinement accepts the field name exposed by the request schema/frontend.
    refine_res = client.post(f"/api/drafts/{job_id}/refine", json={
        "stage": "tone_optimization",
        "reviewer_instructions": "Use concise active voice."
    })
    assert refine_res.status_code == 200
    assert refine_res.json()["status"] == "in_review"
    assert refine_res.json()["current_draft"]["stage_logs"][-1]["status"] == "completed_rerun"

    blocked_export = client.post("/api/publish/export", json={
        "job_id": job_id,
        "export_format": "markdown",
        "exported_by": "pm@gitlab.com"
    })
    assert blocked_export.status_code == 403

    self_approve = client.post(f"/api/drafts/{job_id}/review", json={
        "reviewer": "pm@gitlab.com",
        "role": "content_creator",
        "decision": "approve",
        "comments": "Self approving"
    })
    assert self_approve.status_code == 403

    approve_res = client.post(f"/api/drafts/{job_id}/review", json={
        "reviewer": "reviewer@gitlab.com",
        "role": "technical_reviewer",
        "decision": "approve",
        "comments": "Verified against MR diff."
    })
    assert approve_res.status_code == 200
    assert approve_res.json()["status"] == "approved"

    blocked_gitlab_publish = client.post("/api/publish/gitlab-mr", json={
        "job_id": job_id,
        "exported_by": "reviewer@gitlab.com"
    })
    assert blocked_gitlab_publish.status_code == 503
    assert "GITLAB_TOKEN" in blocked_gitlab_publish.json()["detail"]

    export_res = client.post("/api/publish/export", json={
        "job_id": job_id,
        "export_format": "gitlab_mr",
        "exported_by": "reviewer@gitlab.com"
    })
    assert export_res.status_code == 200
    assert export_res.json()["status"] == "exported"

def test_edge_case_unverified_claim_detection():
    res = client.post("/api/content-jobs", json={
        "title": "Kubernetes Agent Flag Update",
        "content_type": "technical_docs",
        "audience": "Platform Admins",
        "product_area": "Deploy:Kubernetes",
        "target_channel": "https://gitlab.com",
        "owner": "docs@gitlab.com",
        "raw_inputs": "Updated --flux-timeout flag. Note from Slack: maybe this makes deployments 10x faster?"
    })
    job_id = res.json()["id"]
    wf = client.post("/api/agent-workflow/run", json={"job_id": job_id}).json()
    flags = wf["current_draft"]["technical_risk_flags"]
    assert len(flags) >= 2



def test_citation_evaluator_recognizes_project_source_ids():
    from ai.evaluator import evaluate_draft_quality

    context = {"source_confidence": 0.8}
    markdown = (
        "# Example\n\n"
        "Supported statement [SRC-INPUT].\n"
        "Style statement [SRC-STYLE-001].\n"
        "API statement [DOC-101].\n"
    )
    result = evaluate_draft_quality(markdown, "Supported statement", context, [])
    assert result["unique_citations_count"] == 3
    assert "[SRC-INPUT]" in result["citations_detected"]
    assert "[SRC-STYLE-001]" in result["citations_detected"]
    assert "[DOC-101]" in result["citations_detected"]



def test_retrieval_scores_are_finite_and_bounded():
    from ai.retrieval import GitLabKnowledgeRetriever
    import math

    results = GitLabKnowledgeRetriever().retrieve(
        "cache fallback keys matrix pipeline", "release_notes", top_k=3
    )
    assert results
    for result in results:
        score = result["relevance_score"]
        assert isinstance(score, float)
        assert math.isfinite(score)
        assert 0.0 <= score <= 1.0
        assert result["score_type"] == "lexical_jaccard"


def test_context_pack_does_not_call_intake_claims_verified():
    from ai.crew import GitLabMultiAgentEngine

    job = {
        "id": "JOB-TEST",
        "title": "Matrix cache update",
        "content_type": "release_notes",
        "product_area": "Verify:Pipeline Execution",
        "audience": "DevOps Engineers",
        "raw_inputs": "MR !148920: Added cache fallback keys. Requires Runner 17.8+.",
        "source_links": ["https://gitlab.com"],
    }
    context = GitLabMultiAgentEngine().build_context_pack(job)
    assert context["extracted_technical_facts"]
    assert all("not independently verified" in fact for fact in context["extracted_technical_facts"])
    assert context["source_confidence"] <= 0.5
    assert any("not been independently checked" in gap for gap in context["identified_gaps"])



def test_release_note_demo_uses_curated_official_sources_and_safe_facts():
    knowledge = client.get("/api/knowledge").json()
    scenario = next(item for item in knowledge["demo_scenarios"] if item["id"] == "scenario-release-note")

    assert "16.0" in scenario["title"]
    assert "148920" not in scenario["raw_inputs"]
    assert "parallel:matrix" not in scenario["raw_inputs"]
    assert "17.8" not in scenario["raw_inputs"]
    assert "https://docs.gitlab.com/ci/caching/" in scenario["source_links"]
    assert "https://docs.gitlab.com/releases/16/gitlab-16-0-released/" in scenario["source_links"]

    create = client.post("/api/content-jobs", json={
        "title": scenario["title"],
        "content_type": scenario["content_type"],
        "audience": scenario["audience"],
        "product_area": scenario["product_area"],
        "target_channel": scenario["target_channel"],
        "owner": scenario["owner"],
        "review_owner": scenario["review_owner"],
        "raw_inputs": scenario["raw_inputs"],
        "source_links": scenario["source_links"],
    })
    assert create.status_code == 200
    job_id = create.json()["id"]

    context = client.post("/api/context-pack", json={"job_id": job_id}).json()["context_pack"]
    assert context["verified_reference_facts"]
    assert any(fact["source_id"] == "SRC-DOC-103" for fact in context["verified_reference_facts"])
    assert any(fact["source_id"] == "SRC-REL-160" for fact in context["verified_reference_facts"])

    workflow = client.post("/api/agent-workflow/run", json={"job_id": job_id})
    assert workflow.status_code == 200
    markdown = workflow.json()["current_draft"]["markdown_body"]

    assert "fallback_keys" in markdown
    assert "SRC-DOC-103" in markdown
    assert "SRC-REL-160" in markdown
    assert "https://docs.gitlab.com/ci/caching/" in markdown
    assert "https://docs.gitlab.com/releases/16/gitlab-16-0-released/" in markdown
    assert "MR !148920" not in markdown
    assert "parallel:matrix" not in markdown
    assert "Runner 17.8" not in markdown
    assert "GITLAB_DOC_ENGINE_VERIFIED" not in markdown
    assert "pending_human_approval" in markdown
    assert "GitLab introduced the feature in GitLab 16.0" in markdown
    assert "checks the entries in `fallback_keys` in the order listed" in markdown
    assert "up to five fallback keys" in markdown
    assert "stage: build" in markdown
    assert "Lexical relevance" not in markdown


def test_retrieval_excludes_style_guides_from_technical_evidence():
    from ai.retrieval import GitLabKnowledgeRetriever

    results = GitLabKnowledgeRetriever().retrieve(
        "per-cache fallback keys GitLab CI/CD 16.0", "release_notes", top_k=5
    )
    assert results
    assert all(item["category"] != "style_guide" for item in results)
    assert any(item["source_id"] == "SRC-DOC-103" for item in results)
    assert any(item["source_id"] == "SRC-REL-160" for item in results)

def test_safe_evaluation_preserves_draft_and_workflow_status():
    create = client.post("/api/content-jobs", json={
        "title": "Safe Evaluation Endpoint Test",
        "content_type": "technical_docs",
        "audience": "Developers",
        "product_area": "Verify:Pipeline Execution",
        "target_channel": "GitLab Docs",
        "owner": "docs@gitlab.com",
        "raw_inputs": "Document the cache fallback behavior for a CI job.",
        "source_links": ["https://docs.gitlab.com/ci/caching/"],
    })
    assert create.status_code == 200
    job_id = create.json()["id"]
    assert client.post("/api/context-pack", json={"job_id": job_id}).status_code == 200
    workflow = client.post("/api/agent-workflow/run", json={"job_id": job_id})
    assert workflow.status_code == 200

    before = workflow.json()
    before_markdown = before["current_draft"]["markdown_body"]
    before_status = before["status"]

    evaluated = client.post(f"/api/drafts/{job_id}/evaluate")
    assert evaluated.status_code == 200
    result = evaluated.json()
    assert result["content_unchanged"] is True
    assert result["workflow_status_unchanged"] is True
    assert result["status"] == before_status
    assert result["quality_metrics"]["word_count"] > 0

    after = client.get(f"/api/content-jobs/{job_id}").json()
    assert after["status"] == before_status
    assert after["current_draft"]["markdown_body"] == before_markdown
    assert after["current_draft"]["quality_evaluated_at"]

