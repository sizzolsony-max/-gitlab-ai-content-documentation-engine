import re
from typing import List, Dict, Any
from data.knowledge_seed import GITLAB_KNOWLEDGE_BASE

_STOP_WORDS = {
    "about", "after", "also", "among", "and", "are", "been", "being",
    "between", "but", "can", "could", "does", "for", "from", "have",
    "into", "its", "more", "not", "our", "should", "such", "than",
    "that", "the", "their", "them", "then", "there", "these", "they",
    "this", "those", "through", "under", "use", "using", "was", "were",
    "what", "when", "where", "which", "will", "with", "you", "your",
}

def _tokens(value: str) -> set[str]:
    """Normalize text into meaningful alphanumeric tokens."""
    return {
        token for token in re.findall(r"[a-z0-9_:+.-]+", (value or "").lower())
        if len(token) > 2 and token not in _STOP_WORDS
    }


class GitLabKnowledgeRetriever:
    """Lexical retrieval over technical references; scores rank results, not factual confidence."""

    def __init__(self):
        self.knowledge_base = GITLAB_KNOWLEDGE_BASE

    def retrieve(self, query: str, content_type: str, top_k: int = 3) -> List[Dict[str, Any]]:
        query_terms = _tokens(f"{content_type.replace('_', ' ')} {query}")
        if not query_terms:
            return []

        scored = []
        for item in self.knowledge_base:
            if item.get("category") == "style_guide":
                continue
            doc_terms = _tokens(f"{item['title']} {item['content']} {item['category']}")
            overlap = len(query_terms.intersection(doc_terms))
            if not overlap:
                continue
            union_size = len(query_terms.union(doc_terms))
            score = round(overlap / union_size, 3) if union_size else 0.0
            scored.append((score, overlap, item))

        scored.sort(key=lambda row: (row[0], row[1]), reverse=True)
        return [
            {
                "source_id": item["id"],
                "title": item["title"],
                "category": item["category"],
                "snippet": item["content"],
                "source_url": item.get("source_url"),
                "verified_claims": item.get("verified_claims", []),
                "code_example": item.get("code_example"),
                "source_snapshot_date": item.get("source_snapshot_date"),
                "relevance_score": float(score),
                "score_type": "lexical_jaccard",
            }
            for score, _overlap, item in scored[:max(0, top_k)]
        ]
