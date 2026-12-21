from ai.retrieval import GitLabKnowledgeRetriever


def test_release_note_query_retrieves_relevant_technical_sources():
    retriever = GitLabKnowledgeRetriever()
    results = retriever.retrieve(
        query="per-cache fallback keys GitLab CI/CD 16.0",
        content_type="release_notes",
        top_k=5,
    )
    source_ids = {item["source_id"] for item in results}
    assert "SRC-DOC-103" in source_ids
    assert "SRC-REL-160" in source_ids
    assert all(not source_id.startswith("SRC-STYLE-") for source_id in source_ids)


def test_embedding_provider_failure_falls_back_to_lexical(monkeypatch):
    monkeypatch.setenv("ENABLE_SEMANTIC_RETRIEVAL", "true")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    retriever = GitLabKnowledgeRetriever()
    assert retriever.semantic_enabled is True

    def fail_embedding(_texts):
        raise RuntimeError("simulated embedding provider outage")

    monkeypatch.setattr(retriever, "_embed", fail_embedding)
    results = retriever.retrieve(
        query="per-cache fallback keys GitLab CI/CD 16.0",
        content_type="release_notes",
        top_k=5,
    )
    assert results
    assert retriever.semantic_enabled is False
    assert all(item["score_type"] == "lexical_jaccard" for item in results)
