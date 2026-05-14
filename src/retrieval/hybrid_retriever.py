# src/retrieval/hybrid_retriever.py
"""
Hybrid retrieval: combines semantic (dense) + BM25 keyword (sparse) search.
Uses Reciprocal Rank Fusion (RRF) to merge ranked lists.
"""

import math
from rank_bm25 import BM25Okapi
from loguru import logger

from src.ingestion.vector_store import VectorStore
from src.security.rbac import RBACManager


class HybridRetriever:
    def __init__(
        self,
        vector_store: VectorStore,
        rbac: RBACManager,
        semantic_weight: float = 0.7,
        top_k: int = 5,
    ):
        self.vs = vector_store
        self.rbac = rbac
        self.semantic_weight = semantic_weight
        self.keyword_weight = 1 - semantic_weight
        self.top_k = top_k

        # BM25 index is rebuilt on retrieval for simplicity.
        # In production, maintain a pre-built index with updates.
        self._bm25_corpus: list[dict] = []
        self._bm25: BM25Okapi | None = None

    # ── Public ────────────────────────────────────────────────────────────────

    def retrieve(
        self,
        query: str,
        user_email: str,
        top_k: int | None = None,
    ) -> list[dict]:
        """
        Full retrieval pipeline:
        1. Determine accessible sources (RBAC)
        2. Semantic search
        3. Keyword search (BM25 on semantic results, extended pool)
        4. RRF fusion
        5. Return top-k results with provenance
        """
        k = top_k or self.top_k

        # Step 1 — RBAC filtering
        accessible = self.rbac.get_all_accessible_sources(user_email)
        if not accessible:
            logger.warning(f"User {user_email} has no accessible sources")
            return []

        logger.info(f"User {user_email} | accessible sources: {accessible}")

        # Step 2 — Semantic search (fetch larger pool for fusion)
        semantic_hits = self.vs.semantic_search(query, accessible, top_k=k * 3)

        if not semantic_hits:
            return []

        # Step 3 — BM25 on semantic pool
        bm25_hits = self._bm25_rerank(query, semantic_hits)

        # Step 4 — RRF fusion
        fused = self._reciprocal_rank_fusion(
            semantic_hits, bm25_hits, k=60
        )

        # Attach retrieval metadata
        results = []
        for item in fused[:k]:
            item["retrieval_method"] = "hybrid"
            item["user"] = user_email
            results.append(item)

        logger.info(f"Retrieved {len(results)} results for query: '{query[:60]}...'")
        return results

    def route_query(self, query: str) -> list[str]:
        """
        Intelligent query routing: infer which data sources are relevant
        based on keywords in the query.
        """
        query_lower = query.lower()
        routing = []

        rules = {
            "EMPLOYEE_DATA": ["salary", "employee", "headcount", "hire", "staff", "payroll"],
            "HR_DOCS": ["leave", "vacation", "hr policy", "handbook", "maternity", "benefit"],
            "FINANCE_REPORTS": ["revenue", "profit", "financial", "budget", "quarterly", "earnings", "q1", "q2", "q3", "q4"],
            "SECURITY_AUDIT": ["security", "vulnerability", "penetration", "audit", "cve", "compliance", "mfa"],
            "PRODUCT_ROADMAP": ["roadmap", "product", "feature", "launch", "release", "q1 2025"],
            "OPERATIONAL_DATA": ["incident", "outage", "server", "alert", "uptime", "infrastructure", "cpu", "disk"],
        }

        for source, keywords in rules.items():
            if any(kw in query_lower for kw in keywords):
                routing.append(source)

        if not routing:
            routing = ["PUBLIC_DOCS", "OPERATIONAL_DATA"]  # default

        logger.debug(f"Query routing: {routing}")
        return routing

    # ── Internal ──────────────────────────────────────────────────────────────

    def _bm25_rerank(self, query: str, docs: list[dict]) -> list[dict]:
        """Run BM25 on a pool of documents and return ranked results."""
        if not docs:
            return []

        tokenized_corpus = [d["content"].lower().split() for d in docs]
        bm25 = BM25Okapi(tokenized_corpus)
        scores = bm25.get_scores(query.lower().split())

        ranked = sorted(
            zip(docs, scores), key=lambda x: x[1], reverse=True
        )
        return [{"score": score, **doc} for doc, score in ranked]

    def _reciprocal_rank_fusion(
        self, semantic: list[dict], keyword: list[dict], k: int = 60
    ) -> list[dict]:
        """
        RRF: score = Σ 1/(k + rank_i) across ranking systems.
        Merges semantic and keyword ranking into a single ranked list.
        """
        rrf_scores: dict[str, float] = {}
        doc_map: dict[str, dict] = {}

        def _get_id(doc: dict) -> str:
            return doc.get("metadata", {}).get("doc_id") or doc.get("content", "")[:100]

        # Semantic ranks
        for rank, doc in enumerate(semantic):
            doc_id = _get_id(doc)
            rrf_scores[doc_id] = rrf_scores.get(doc_id, 0) + self.semantic_weight / (k + rank + 1)
            doc_map[doc_id] = doc

        # Keyword ranks
        for rank, doc in enumerate(keyword):
            doc_id = _get_id(doc)
            rrf_scores[doc_id] = rrf_scores.get(doc_id, 0) + self.keyword_weight / (k + rank + 1)
            if doc_id not in doc_map:
                doc_map[doc_id] = doc

        # Sort by RRF score
        sorted_ids = sorted(rrf_scores, key=lambda x: rrf_scores[x], reverse=True)
        results = []
        for doc_id in sorted_ids:
            doc = dict(doc_map[doc_id])
            doc["rrf_score"] = round(rrf_scores[doc_id], 6)
            results.append(doc)

        return results
