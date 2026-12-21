from ai.evaluator import evaluate_draft_quality


def _context():
    return {
        "verified_reference_facts": [
            {
                "claim": "Each cache entry supports up to five fallback keys.",
                "source_id": "SRC-DOC-103",
            }
        ]
    }


def test_evaluator_rewards_claim_with_matching_source_anchor():
    markdown = """# Release note\n\n## Behavior\nEach cache entry supports up to five fallback keys. [SRC-DOC-103]\n\n## Example\n1. Configure a cache key.\n"""
    result = evaluate_draft_quality(markdown, "", _context(), [])
    assert result["citation_completeness_score"] == 100.0
    assert result["source_grounding_score"] == 100.0
    assert result["hallucination_guard_status"] == "PASSED"


def test_evaluator_flags_missing_source_anchor():
    markdown = """# Release note\n\n## Behavior\nEach cache entry supports up to five fallback keys.\n\n## Example\n1. Configure a cache key.\n"""
    result = evaluate_draft_quality(markdown, "", _context(), [])
    assert result["citation_completeness_score"] == 0.0
    assert result["source_grounding_score"] == 0.0
    assert result["hallucination_guard_status"] == "NEEDS_HUMAN_VERIFICATION"


def test_evaluator_deducts_unresolved_risks():
    markdown = """# Release note\n\n## Behavior\nEach cache entry supports up to five fallback keys. [SRC-DOC-103]\n\n## Example\n1. Configure a cache key.\n"""
    clean = evaluate_draft_quality(markdown, "", _context(), [])
    flagged = evaluate_draft_quality(markdown, "", _context(), ["Needs SME confirmation"])
    assert flagged["risk_penalty_points"] == 5.0
    assert flagged["overall_quality_score"] < clean["overall_quality_score"]
    assert flagged["hallucination_guard_status"] == "NEEDS_HUMAN_VERIFICATION"


def test_evaluator_flags_unknown_source_ids():
    context = _context()
    markdown = """# Release note\n\n## Behavior\nEach cache entry supports up to five fallback keys. [SRC-DOC-103] [SRC-FAKE-999]\n\n## Example\n1. Configure a cache key.\n"""
    result = evaluate_draft_quality(markdown, "", context, [])
    assert result["unknown_citations"] == ["SRC-FAKE-999"]
    assert result["unknown_citation_penalty_points"] == 10.0
    assert result["hallucination_guard_status"] == "NEEDS_HUMAN_VERIFICATION"
