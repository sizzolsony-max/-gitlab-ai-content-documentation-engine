from ai.evaluator import evaluate_draft_quality


def _context_pack():
    facts = [
        {"source_id": "SRC-REL-160", "claim": "GitLab 16.0 introduced per-cache fallback cache keys."},
        {"source_id": "SRC-REL-160", "claim": "The GitLab 16.0 release note describes the offering as GitLab Self-Managed."},
        {"source_id": "SRC-REL-160", "claim": "The GitLab 16.0 release note states that up to five fallback keys can be configured for each job cache."},
        {"source_id": "SRC-DOC-103", "claim": "Each cache entry supports up to five fallback keys."},
        {"source_id": "SRC-DOC-103", "claim": "Fallback keys are searched in order until a cache is found. If no cache is found, the job runs without using a cache."},
        {"source_id": "SRC-DOC-103", "claim": "The current GitLab CI/CD caching documentation lists Free, Premium, and Ultimate tiers and GitLab.com, GitLab Self-Managed, and GitLab Dedicated offerings."},
    ]
    return {"verified_reference_facts": facts, "source_confidence": 0.5}


def _complete_draft():
    fence = chr(96) * 3
    return """# Per-cache fallback keys

## Source-backed Technical Details
- GitLab 16.0 introduced per-cache fallback cache keys. [SRC-REL-160]
- The GitLab 16.0 release note describes the offering as GitLab Self-Managed. [SRC-REL-160]
- The GitLab 16.0 release note states that up to five fallback keys can be configured for each job cache. [SRC-REL-160]
- Each cache entry supports up to five fallback keys. [SRC-DOC-103]
- Fallback keys are searched in order until a cache is found. If no cache is found, the job runs without using a cache. [SRC-DOC-103]
- The current GitLab CI/CD caching documentation lists Free, Premium, and Ultimate tiers and GitLab.com, GitLab Self-Managed, and GitLab Dedicated offerings. [SRC-DOC-103]

## Example Configuration
""" + fence + """yaml
test-job:
  script:
    - echo test
""" + fence


def test_complete_source_grounded_release_note_scores_full_readiness():
    result = evaluate_draft_quality(_complete_draft(), "", _context_pack(), [])
    assert result["citation_completeness_score"] == 100.0
    assert result["structure_score"] == 100.0
    assert result["source_grounding_score"] == 100.0
    assert result["overall_quality_score"] == 100.0
    assert result["verified_claims_supported"] == 6
    assert result["hallucination_guard_status"] == "PASSED"


def test_missing_claim_reduces_grounding_score_even_when_source_is_cited():
    draft = _complete_draft().replace(
        "- The current GitLab CI/CD caching documentation lists Free, Premium, and Ultimate tiers and GitLab.com, GitLab Self-Managed, and GitLab Dedicated offerings. [SRC-DOC-103]\n",
        ""
    )
    result = evaluate_draft_quality(draft, "", _context_pack(), [])
    assert result["citation_completeness_score"] == 100.0
    assert result["source_grounding_score"] < 100.0
    assert result["overall_quality_score"] < 100.0
    assert result["hallucination_guard_status"] == "NEEDS_HUMAN_VERIFICATION"


def test_unresolved_risks_are_visible_and_reduce_score():
    result = evaluate_draft_quality(_complete_draft(), "", _context_pack(), ["Confirm target offering"])
    assert result["risk_penalty_points"] == 5.0
    assert result["overall_quality_score"] == 95.0
    assert result["hallucination_guard_status"] == "NEEDS_HUMAN_VERIFICATION"


def test_no_curated_facts_does_not_receive_inflated_grounding_score():
    fence = chr(96) * 3
    draft = "# Draft\n\n## Details\n\n" + fence + "yaml\nkey: value\n" + fence
    result = evaluate_draft_quality(
        draft,
        "",
        {"verified_reference_facts": [], "source_confidence": 0.99},
        ["No authoritative source retrieved"],
    )
    assert result["citation_completeness_score"] == 0.0
    assert result["source_grounding_score"] == 0.0
    assert result["overall_quality_score"] < 50.0
