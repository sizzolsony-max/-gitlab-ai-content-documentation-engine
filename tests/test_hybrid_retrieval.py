from types import SimpleNamespace

from ai.retrieval import GitLabKnowledgeRetriever


def test_retrieval_defaults_to_lexical_and_excludes_style_guides(monkeypatch):
    monkeypatch.delenv("ENABLE_SEMANTIC_RETRIEVAL", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    results = GitLabKnowledgeRetriever().retrieve(
        "per-cache fallback keys", "release_notes", top_k=5
    )
    assert results
    assert results[0]["score_type"] == "lexical_jaccard"
    assert all(item["category"] != "style_guide" for item in results)


def test_hybrid_retrieval_uses_embeddings_when_enabled(monkeypatch):
    monkeypatch.setenv("ENABLE_SEMANTIC_RETRIEVAL", "true")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("EMBEDDING_MODEL", "gemini/test-embedding")

    def fake_embedding(model, input, api_key=None):
        vectors = []
        for value in input:
            if value == "release notes cache fallback keys":
                vectors.append({"embedding": [1.0, 0.0]})
            elif "caching" in value.lower() or "fallback" in value.lower():
                vectors.append({"embedding": [1.0, 0.0]})
            else:
                vectors.append({"embedding": [0.0, 1.0]})
        return {"data": vectors}

    monkeypatch.setitem(__import__("sys").modules, "litellm", SimpleNamespace(embedding=fake_embedding))
    retriever = GitLabKnowledgeRetriever()
    results = retriever.retrieve("cache fallback keys", "release_notes", top_k=5)

    assert results
    assert results[0]["score_type"] == "hybrid_embedding_lexical"
    assert results[0]["source_id"] == "SRC-DOC-103"
    assert "lexical_score" in results[0]


def test_embedding_provider_failure_falls_back_to_lexical(monkeypatch):
    monkeypatch.setenv("ENABLE_SEMANTIC_RETRIEVAL", "true")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setitem(
        __import__("sys").modules,
        "litellm",
        SimpleNamespace(embedding=lambda **kwargs: (_ for _ in ()).throw(RuntimeError("offline"))),
    )
    results = GitLabKnowledgeRetriever().retrieve("fallback cache keys", "release_notes")
    assert results
    assert results[0]["score_type"] == "lexical_jaccard"
