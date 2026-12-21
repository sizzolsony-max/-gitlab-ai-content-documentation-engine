from ai.crew import GitLabMultiAgentEngine


def _job():
    return {
        "id": "JOB-TEST-LLM",
        "title": "Per-cache fallback keys",
        "content_type": "release_notes",
        "audience": "DevOps engineers",
        "target_channel": "GitLab documentation",
        "expected_length": "short",
        "product_area": "Verify:Pipeline Execution",
        "owner": "docs@example.com",
        "raw_inputs": "Prepare a release note from the curated official reference. Verify numeric claims before publication.",
    }


def _context(gaps=None):
    return {
        "normalized_summary": "A source-grounded release note context.",
        "retrieved_references": [{
            "source_id": "SRC-DOC-103",
            "title": "GitLab CI/CD caching",
            "snippet": "Each cache entry supports up to five fallback keys.",
            "source_url": "https://docs.gitlab.com/ci/caching/",
            "verified_claims": ["Each cache entry supports up to five fallback keys."],
        }],
        "verified_reference_facts": [{
            "claim": "Each cache entry supports up to five fallback keys.",
            "source_id": "SRC-DOC-103",
            "source_url": "https://docs.gitlab.com/ci/caching/",
        }],
        "identified_gaps": gaps or [],
    }


def _draft():
    return """---\ntitle: Per-cache fallback keys\nreview_status: pending_human_approval\n---\n\n# Per-cache fallback keys\n\n## Source-backed behavior\n- Each cache entry supports up to five fallback keys. [SRC-DOC-103]\n\n## Example\n1. Confirm the cache configuration for your project.\n"""


def test_live_llm_runs_when_curated_facts_exist_even_if_review_gaps_remain(monkeypatch):
    monkeypatch.setenv("ENABLE_LIVE_LLM_DRAFTING", "true")
    engine = GitLabMultiAgentEngine()
    engine.api_key = "test-provider-key"
    calls = []
    def fake_crew(**kwargs):
        calls.append(kwargs)
        return _draft(), [
            {"agent": name, "framework": "CrewAI", "status": "completed", "duration_ms": 1, "summary": "mocked"}
            for name in ["context_reader", "documentation_writer", "technical_reviewer", "tone_optimizer", "publishing_coordinator"]
        ]
    monkeypatch.setattr("ai.crew.run_documentation_crew", fake_crew)

    result = engine.run_full_workflow(
        _job(), _context(["Verify the numeric claim against the current target version."])
    )

    assert len(calls) == 1
    assert result["publishing_metadata"]["execution_mode"] == "crewai_sequential_multi_agent"
    assert len(result["stage_logs"]) == 5
    assert "Verify the numeric claim against the current target version." in result["technical_risk_flags"]
    assert any("Human technical verification" in flag for flag in result["technical_risk_flags"])
    assert result["quality_metrics"]["hallucination_guard_status"] == "NEEDS_HUMAN_VERIFICATION"


def test_live_llm_provider_failure_falls_back_to_grounded_workflow(monkeypatch):
    monkeypatch.setenv("ENABLE_LIVE_LLM_DRAFTING", "true")
    engine = GitLabMultiAgentEngine()
    engine.api_key = "test-provider-key"

    def fail_provider(*_args, **_kwargs):
        raise TimeoutError("simulated provider timeout")

    monkeypatch.setattr("ai.crew.run_documentation_crew", fail_provider)
    result = engine.run_full_workflow(_job(), _context())

    assert result["publishing_metadata"]["execution_mode"] == "grounded_pipeline"
    assert result["stage_logs"][0]["agent"] == "llm_fallback_guard"
    assert result["stage_logs"][0]["status"] == "recovered"



def test_crewai_output_frontmatter_is_rebuilt_with_pending_human_approval(monkeypatch):
    monkeypatch.setenv("ENABLE_LIVE_LLM_DRAFTING", "true")
    engine = GitLabMultiAgentEngine()
    engine.api_key = "test-provider-key"
    logs = [
        {"agent": name, "framework": "CrewAI", "status": "completed", "duration_ms": 1, "summary": "mocked"}
        for name in ["context_reader", "documentation_writer", "technical_reviewer", "tone_optimizer", "publishing_coordinator"]
    ]
    monkeypatch.setattr(
        "ai.crew.run_documentation_crew",
        lambda **kwargs: ("---\\ntitle: Wrong title\\nreview_status: approved\\n---\\n# Draft", logs),
    )

    result = engine.run_full_workflow(_job(), _context())
    markdown = result["markdown_body"]

    assert markdown.startswith("---\\n")
    assert 'title: "Per-cache fallback keys"' in markdown
    assert 'review_status: "pending_human_approval"' in markdown
    assert "review_status: approved" not in markdown
