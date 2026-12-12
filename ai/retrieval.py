import re
from typing import List, Dict, Any
from data.knowledge_seed import GITLAB_KNOWLEDGE_BASE

# Common words that add little value to a lexical relevance comparison.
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
    """
    Lightweight lexical retriever over the seeded knowledge base.
    Scores are heuristic keyword relevance indicators, never factual confidence.
    """

    def __init__(self):
        self.knowledge_base = GITLAB_KNOWLEDGE_BASE

    def retrieve(self, query: str, content_type: str, top_k: int = 3) -> List[Dict[str, Any]]:
        query_terms = _tokens(f"{content_type.replace('_', ' ')} {query}")
        if not query_terms:
            return []

        scored = []
        for item in self.knowledge_base:
            doc_text = f"{item['title']} {item['content']} {item['category']}"
            doc_terms = _tokens(doc_text)
            overlap = len(query_terms.intersection(doc_terms))
            if not overlap:
                continue

            # Jaccard score avoids substring matches and remains finite for empty sets.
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
                "relevance_score": float(score),
                "score_type": "lexical_jaccard"
            }
            for score, _overlap, item in scored[:max(0, top_k)]
        ]
