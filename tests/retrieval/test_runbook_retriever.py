"""Tests for local retrieval, semantic ranking, and no-match behavior."""

import pytest

from app.retrieval.runbook_retriever import Runbook, RunbookRetriever, cosine


def test_database_retrieval():
    sources = RunbookRetriever().retrieve("database connection timeout connection pool exhausted")
    assert sources[0].id == "database-pool"
    assert 0 < sources[0].score <= 1


def test_unknown_query():
    assert RunbookRetriever().retrieve("xyzzynonsense") == []


def test_semantic_ranking_with_fake_vectors():
    index = RunbookRetriever([Runbook("a", "First", "Alpha"), Runbook("b", "Second", "Beta")])
    sources = index.retrieve("question", embed=lambda texts: [[1, 0], [0, 1], [1, 0]])
    assert [source.id for source in sources] == ["b"]


def test_empty_index_and_dimensions():
    assert RunbookRetriever([]).retrieve("anything") == []
    assert cosine([0], [1]) == 0
    with pytest.raises(ValueError):
        cosine([1], [1, 2])


def test_invalid_embedding_count():
    with pytest.raises(ValueError):
        RunbookRetriever().retrieve("question", embed=lambda texts: [[1, 0]])
