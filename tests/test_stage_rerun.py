from ai.crew import GitLabMultiAgentEngine


def _engine():
    # Avoid initializing the retriever; these tests exercise deterministic rerun logic.
    return GitLabMultiAgentEngine.__new__(GitLabMultiAgentEngine)


def _job():
    return {"raw_inputs": "Write a release note from official sources."}


def _context():
    return {
        "verified_reference_facts": [
            {
                "claim": "Each cache entry supports up to five fallback keys.",
                "source_id": "SRC-DOC-103",
            }
        ],
        "retrieved_references": [{"source_id": "SRC-DOC-103"}],
    }


def _draft():
    return {
        "markdown_body": (
            "---\ntitle: Example\nreview_status: pending_human_approval\n---\n\n"
            "# Example\n\n## Behavior\n"
            "Each cache entry supports up to five fallback keys. [SRC-DOC-103]\n"
        ),
        "technical_risk_flags": [],
        "reviewer_questions": [],
        "stage_logs": [],
    }


def test_technical_review_always_retains_human_verification_warning():
    result = _engine().refine_stage(
        _job(), _context(), _draft(), "technical_review", ""
    )
    assert "Human technical verification" in result["markdown_body"]
    assert result["technical_risk_flags"]
    assert result["quality_metrics"]["hallucination_guard_status"] == "NEEDS_HUMAN_VERIFICATION"
    assert len(result["stage_logs"]) == 1


def test_technical_review_flags_missing_source_anchor():
    draft = _draft()
    draft["markdown_body"] = draft["markdown_body"].replace(" [SRC-DOC-103]", "")
    result = _engine().refine_stage(
        _job(), _context(), draft, "technical_review", ""
    )
    assert any("matching claim and source anchor" in flag for flag in result["technical_risk_flags"])


def test_publish_prep_never_changes_pending_approval_to_approved():
    draft = _draft()
    result = _engine().refine_stage(
        _job(), _context(), draft, "publish_prep", ""
    )
    assert "review_status: pending_human_approval" in result["markdown_body"]
    assert "approved_by_" not in result["markdown_body"]


def test_unsupported_rerun_stage_is_rejected():
    try:
        _engine().refine_stage(_job(), _context(), _draft(), "unknown_stage", "")
    except ValueError as exc:
        assert "Unsupported selective rerun stage" in str(exc)
    else:
        raise AssertionError("Unknown stage should be rejected")
