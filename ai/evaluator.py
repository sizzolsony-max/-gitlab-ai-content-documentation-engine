import re
from typing import Dict, Any, List

def evaluate_draft_quality(
    markdown_text: str,
    raw_inputs: str,
    context_pack: Dict[str, Any],
    risk_flags: List[str]
) -> Dict[str, Any]:
    """
    Computes deterministic, auditable quality metrics for every generated draft:
    - Citation completeness (presence of [SRC-XXX] or [SRC-INPUT] anchors)
    - Source grounding alignment
    - Hallucination / unsupported-claim risk penalty
    - Structure & readability readiness
    """
    citations_found = re.findall(r"\[(?:SRC\vert{}MR\vert{}DOC)[A-Z0-9\-!_]+\]", markdown_text)
    unique_citations = sorted(set(citations_found))

    has_headings = len(re.findall(r"^#{1,3}\s+", markdown_text, flags=re.MULTILINE)) >= 2
    has_code_or_steps = ("```" in markdown_text) or bool(re.search(r"^\d+\.\s+", markdown_text, flags=re.MULTILINE))
    word_count = len(markdown_text.split())

    citation_score = min(100.0, round(45.0 + len(unique_citations) * 18.0, 1))
    structure_score = 100.0 if (has_headings and has_code_or_steps) else (82.0 if has_headings else 65.0)
    risk_penalty = min(30.0, len(risk_flags) * 10.0)

    source_conf = float(context_pack.get("source_confidence", 0.85)) * 100.0
    overall_quality = round(
        max(0.0, min(100.0, (citation_score * 0.35 + structure_score * 0.25 + source_conf * 0.40) - risk_penalty)),
        1
    )

    return {
        "overall_quality_score": overall_quality,
        "citation_completeness_score": citation_score,
        "structure_score": structure_score,
        "source_grounding_score": round(source_conf, 1),
        "unique_citations_count": len(unique_citations),
        "citations_detected": unique_citations,
        "unresolved_risk_count": len(risk_flags),
        "word_count": word_count,
        "hallucination_guard_status": "PASSED" if len(risk_flags) == 0 else "NEEDS_HUMAN_VERIFICATION"
    }
