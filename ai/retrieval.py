from typing import List, Dict, Any
from data.knowledge_seed import GITLAB_KNOWLEDGE_BASE

class GitLabKnowledgeRetriever:
    """
    Lightweight keyword-overlap retriever over the seeded GitLab knowledge base.
    Scores are heuristic relevance indicators, not factual confidence estimates.
    """

    def __init__(self):
        self.knowledge_base = GITLAB_KNOWLEDGE_BASE

    def retrieve(self, query: str, content_type: str, top_k: int = 3) -> List[Dict[str, Any]]:
        enriched_query = f"{content_type.replace('_', ' ')} {query}".lower()
        query_terms = set(word for word in enriched_query.split() if len(word) > 3)

        scored = []
        for item in self.knowledge_base:
            doc_text = f"{item['title']} {item['content']} {item['category']}".lower()
            overlap = sum(1 for term in query_terms if term in doc_text)
            if overlap == 0:
                continue
            # Transparent lexical-overlap ratio; this is not semantic similarity.
            score = round(overlap / max(len(query_terms), 1), 3)
            scored.append((score, item))

        scored.sort(key=lambda x: x[0], reverse=True)

        results = []
        for score, item in scored[:top_k]:
            results.append({
                "source_id": item["id"],
                "title": item["title"],
                "category": item["category"],
                "snippet": item["content"],
                "confidence_score": score
            })
        return results
