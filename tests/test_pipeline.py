# tests/test_pipeline.py
"""
Integration tests for the Enterprise RAG pipeline.
Run: pytest tests/ -v
"""

import pytest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.security.rbac import RBACManager
from src.ingestion.document_loader import DocumentLoader, Document


@pytest.fixture
def rbac(tmp_path):
    """RBAC manager with test policies."""
    import json
    policies_dir = tmp_path / "policies"
    policies_dir.mkdir()

    access_policies = {
        "data_sources": {
            "FINANCE_REPORTS": {"allowed_roles": ["finance_team", "executive"], "sensitivity": "restricted"},
            "PUBLIC_DOCS": {"allowed_roles": ["*"], "sensitivity": "public"},
            "SECURITY_AUDIT": {"allowed_roles": ["security_team"], "sensitivity": "confidential"},
        }
    }
    user_roles = {
        "users": {
            "alice@test.com": {"roles": ["finance_team"], "department": "Finance"},
            "bob@test.com": {"roles": ["security_team"], "department": "Security"},
            "admin@test.com": {"roles": ["*"], "department": "IT"},
            "intern@test.com": {"roles": ["viewer"], "department": "General"},
        }
    }
    (policies_dir / "access_policies.json").write_text(json.dumps(access_policies))
    (policies_dir / "user_roles.json").write_text(json.dumps(user_roles))

    return RBACManager(str(policies_dir))


class TestRBAC:
    def test_finance_user_can_access_finance(self, rbac):
        assert rbac.can_access("alice@test.com", "FINANCE_REPORTS") is True

    def test_finance_user_cannot_access_security(self, rbac):
        assert rbac.can_access("alice@test.com", "SECURITY_AUDIT") is False

    def test_public_accessible_by_anyone(self, rbac):
        assert rbac.can_access("intern@test.com", "PUBLIC_DOCS") is True

    def test_admin_can_access_everything(self, rbac):
        assert rbac.can_access("admin@test.com", "SECURITY_AUDIT") is True
        assert rbac.can_access("admin@test.com", "FINANCE_REPORTS") is True

    def test_unknown_user_denied(self, rbac):
        assert rbac.can_access("ghost@test.com", "FINANCE_REPORTS") is False

    def test_filter_accessible_sources(self, rbac):
        sources = rbac.filter_accessible_sources("alice@test.com", ["FINANCE_REPORTS", "SECURITY_AUDIT", "PUBLIC_DOCS"])
        assert "FINANCE_REPORTS" in sources
        assert "SECURITY_AUDIT" not in sources
        assert "PUBLIC_DOCS" in sources

    def test_get_all_accessible_sources_for_finance(self, rbac):
        sources = rbac.get_all_accessible_sources("alice@test.com")
        assert "FINANCE_REPORTS" in sources
        assert "PUBLIC_DOCS" in sources
        assert "SECURITY_AUDIT" not in sources


class TestDocumentLoader:
    def test_chunking_splits_long_text(self):
        from src.ingestion.document_loader import _chunk_text
        text = " ".join([f"word{i}" for i in range(2000)])
        chunks = _chunk_text(text, chunk_size=100, overlap=20)
        assert len(chunks) > 1
        assert all(len(c) > 0 for c in chunks)

    def test_chunking_short_text_returns_one_chunk(self):
        from src.ingestion.document_loader import _chunk_text
        text = "Short text with few words"
        chunks = _chunk_text(text)
        assert len(chunks) == 1

    def test_document_dataclass(self):
        doc = Document(
            doc_id="test_001",
            content="Test content",
            source_type="document",
            data_source="PUBLIC_DOCS",
            filename="test.txt",
            metadata={"title": "Test"},
        )
        d = doc.to_dict()
        assert d["doc_id"] == "test_001"
        assert d["title"] == "Test"


class TestHybridRetriever:
    def test_rrf_fusion_merges_correctly(self):
        """Test that RRF correctly merges two ranked lists."""
        from src.retrieval.hybrid_retriever import HybridRetriever

        # Mock dependencies
        class MockVS:
            def semantic_search(self, *a, **k):
                return []
        class MockRBAC:
            def get_all_accessible_sources(self, *a):
                return ["PUBLIC_DOCS"]

        retriever = HybridRetriever(MockVS(), MockRBAC())

        docs = [
            {"content": f"doc {i}", "score": 1.0 - i*0.1, "metadata": {}, "source": f"file{i}.txt", "data_source": "PUBLIC_DOCS"}
            for i in range(5)
        ]
        fused = retriever._reciprocal_rank_fusion(docs, list(reversed(docs)))

        assert len(fused) == 5
        for d in fused:
            assert "rrf_score" in d


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
