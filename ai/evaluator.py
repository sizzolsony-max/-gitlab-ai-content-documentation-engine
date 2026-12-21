import re
from typing import Dict, Any, List


def _normalised_tokens(value: str) -> set[str]:
    """Return meaningful lowercase tokens for conservative claim-to-line matching."""
    return {
        token
        for token in re.findall(r"[a-z0-9]+", (value or "").lower())
        if len(token) > 2
    }


def _claim_is_present_with_its_source(claim: str, source_id: str, markdown_text: str) -> bool:
    """Require a close claim match on a line carrying its source anchor.

    This lexical coverage check is not semantic entailment or proof that a
    linked web page is still accurate.
    """
    claim_tokens = _normalised_tokens(claim)
    if not claim_tokens:
        return False

    for line in markdown_text.splitlines():
        if f"[{source_id}]" not in line:
            continue
        line_tokens = _normalised_tokens(line)
        coverage = len(claim_tokens.intersection(line_tokens)) / len(claim_tokens)
        if coverage >= 0.80:
            return True
    return False


def evaluate_draft_quality(
    markdown_text: str,
    raw_inputs: str,
    context_pack: Dict[str, Any],
    risk_flags: List[str]
) -> Dict[str, Any]:
    """Compute explainable draft-readiness metrics, not a factuality probability."""
    citations_found = re.findall(r"\[((?:SRC|MR|DOC)-[A-Z0-9_-]+)\]", markdown_text)
    unique_citations = sorted(set(citations_found))

    verified_facts = context_pack.get("verified_reference_facts") or []
    known_source_ids = {
        item.get("source_id") or item.get("id")
        for item in (context_pack.get("retrieved_references") or [])
        if item.get("source_id") or item.get("id")
    }
    known_source_ids.update(
        fact.get("source_id") for fact in verified_facts if fact.get("source_id")
    )
    known_source_ids.add("SRC-INPUT")
    unknown_citations = sorted(set(unique_citations) - known_source_ids)
    required_source_ids = sorted({
        fact.get("source_id")
        for fact in verified_facts
        if fact.get("source_id")
    })
    cited_source_ids = {
        source_id for source_id in required_source_ids
        if f"[{source_id}]" in markdown_text
    }
    citation_score = (
        round(len(cited_source_ids) / len(required_source_ids) * 100, 1)
        if required_source_ids else 0.0
    )

    supported_facts = [
        fact for fact in verified_facts
        if fact.get("claim") and fact.get("source_id")
        and _claim_is_present_with_its_source(
            fact["claim"], fact["source_id"], markdown_text
        )
    ]
    source_grounding_score = (
        round(len(supported_facts) / len(verified_facts) * 100, 1)
        if verified_facts else 0.0
    )

    has_headings = len(re.findall(r"^#{1,3}\s+", markdown_text, flags=re.MULTILINE)) >= 2
    has_code_or_steps = (chr(96) * 3 in markdown_text) or bool(
        re.search(r"^\d+\.\s+", markdown_text, flags=re.MULTILINE)
    )
    structure_score = 100.0 if (has_headings and has_code_or_steps) else (
        82.0 if has_headings else 65.0
    )

    risk_penalty = min(20.0, len(risk_flags) * 5.0)
    unknown_citation_penalty = min(20.0, len(unknown_citations) * 10.0)
    overall_quality = round(max(0.0, min(
        100.0,
        citation_score * 0.35
        + structure_score * 0.25
        + source_grounding_score * 0.40
        - risk_penalty
        - unknown_citation_penalty
    )), 1)

    all_claims_supported = (
        bool(verified_facts)
        and len(supported_facts) == len(verified_facts)
        and not unknown_citations
    )
    return {
        "overall_quality_score": overall_quality,
        "citation_completeness_score": citation_score,
        "structure_score": structure_score,
        "source_grounding_score": source_grounding_score,
        "unique_citations_count": len(unique_citations),
        "citations_detected": [f"[{source_id}]" for source_id in unique_citations],
        "unresolved_risk_count": len(risk_flags),
        "risk_penalty_points": risk_penalty,
        "unknown_citations": unknown_citations,
        "unknown_citation_count": len(unknown_citations),
        "unknown_citation_penalty_points": unknown_citation_penalty,
        "verified_claims_supported": len(supported_facts),
        "verified_claims_total": len(verified_facts),
        "required_sources_cited": len(cited_source_ids),
        "required_sources_total": len(required_source_ids),
        "word_count": len(markdown_text.split()),
        "hallucination_guard_status": (
            "PASSED" if all_claims_supported and not risk_flags
            else "NEEDS_HUMAN_VERIFICATION"
        ),
        "scoring_note": (
            "Measures citation coverage, curated-claim presence, structure, and unresolved risks. "
            "It is not a factual-accuracy probability; a human must verify the linked sources."
        ),
    }
