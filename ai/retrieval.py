import math
import os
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


def _cosine(left: List[float], right: List[float]) -> float:
    """Return cosine similarity, safely handling empty or zero vectors."""
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if not left_norm or not right_norm:
        return 0.0
    # Map cosine [-1, 1] to [0, 1] for a stable ranking score.
    return max(0.0, min(1.0, (dot / (left_norm * right_norm) + 1.0) / 2.0))


class GitLabKnowledgeRetriever:
    """Hybrid lexical/embedding retrieval; relevance ranks sources, never proves claims."""

    def __init__(self):
        self.knowledge_base = GITLAB_KNOWLEDGE_BASE
        self.semantic_enabled = (
            os.getenv("ENABLE_SEMANTIC_RETRIEVAL", "false").lower() in {"1", "true", "yes"}
            and bool(os.getenv("GEMINI_API_KEY"))
        )
        self.embedding_model = os.getenv("EMBEDDING_MODEL", "gemini/text-embedding-004")
        self._document_embeddings = None

    def _embed(self, texts: List[str]) -> List[List[float]]:
        """Use LiteLLM's embedding interface so the provider can be configured."""
        from litellm import embedding

        response = embedding(
            model=self.embedding_model,
            input=texts,
            api_key=os.getenv("GEMINI_API_KEY"),
        )
        return [list(item["embedding"]) for item in response["data"]]

    def _semantic_scores(self, query: str, documents: List[str]) -> List[float]:
        if self._document_embeddings is None:
            self._document_embeddings = self._embed(documents)
        query_embedding = self._embed([query])[0]
        return [_cosine(query_embedding, vector) for vector in self._document_embeddings]

    def retrieve(self, query: str, content_type: str, top_k: int = 3) -> List[Dict[str, Any]]:
        query_text = f"{content_type.replace('_', ' ')} {query}"
        query_terms = _tokens(query_text)
        eligible = [item for item in self.knowledge_base if item.get("category") != "style_guide"]
        if not eligible or (not query_terms and not self.semantic_enabled):
            return []

        documents = [
            f"{item['title']} {item['content']} {item['category']}" for item in eligible
        ]
        lexical_scores = []
        for doc in documents:
            doc_terms = _tokens(doc)
            overlap = len(query_terms.intersection(doc_terms))
            union_size = len(query_terms.union(doc_terms))
            lexical_scores.append(overlap / union_size if union_size else 0.0)

        score_type = "lexical_jaccard"
        final_scores = lexical_scores
        if self.semantic_enabled:
            try:
                semantic_scores = self._semantic_scores(query_text, documents)
                # Semantic similarity handles paraphrases; lexical overlap preserves exact
                # product names, versions, API paths, and configuration identifiers.
                final_scores = [
                    0.65 * semantic + 0.35 * lexical
                    for semantic, lexical in zip(semantic_scores, lexical_scores)
                ]
                score_type = "hybrid_embedding_lexical"
            except Exception:
                # Retrieval remains available if the embedding provider is unavailable.
                self.semantic_enabled = False

        ranked = sorted(
            zip(final_scores, lexical_scores, eligible),
            key=lambda row: (row[0], row[1]),
            reverse=True,
        )
        results = []
        for score, lexical_score, item in ranked[:max(0, top_k)]:
            if score <= 0:
                continue
            results.append({
                "source_id": item["id"],
                "title": item["title"],
                "category": item["category"],
                "snippet": item["content"],
                "source_url": item.get("source_url"),
                "verified_claims": item.get("verified_claims", []),
                "code_example": item.get("code_example"),
                "source_snapshot_date": item.get("source_snapshot_date"),
                "relevance_score": round(float(score), 4),
                "lexical_score": round(float(lexical_score), 4),
                "score_type": score_type,
            })
        return results
