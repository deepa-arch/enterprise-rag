# src/ingestion/vector_store.py
"""
ChromaDB-backed vector store for semantic search.
Handles embedding, indexing, and RBAC-filtered retrieval.
"""

import chromadb
from chromadb.config import Settings as ChromaSettings
from sentence_transformers import SentenceTransformer
from loguru import logger
from pathlib import Path

from src.ingestion.document_loader import Document


class VectorStore:
    COLLECTION_NAME = "enterprise_docs"

    def __init__(self, persist_dir: str = "./data/vectorstore", model_name: str = "all-MiniLM-L6-v2"):
        self.persist_dir = persist_dir
        Path(persist_dir).mkdir(parents=True, exist_ok=True)

        logger.info(f"Loading embedding model: {model_name}")
        self.embedder = SentenceTransformer(model_name)

        self.client = chromadb.PersistentClient(
            path=persist_dir,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info(f"Vector store ready. Documents indexed: {self.collection.count()}")

    def index_documents(self, documents: list[Document], batch_size: int = 64):
        """Embed and index documents into ChromaDB."""
        if not documents:
            logger.warning("No documents to index")
            return

        logger.info(f"Indexing {len(documents)} document chunks...")

        for i in range(0, len(documents), batch_size):
            batch = documents[i : i + batch_size]
            texts = [d.content for d in batch]
            ids = [d.doc_id for d in batch]
            metadatas = [
                {
                    "source_type": d.source_type,
                    "data_source": d.data_source,
                    "filename": d.filename,
                    **{k: str(v) for k, v in d.metadata.items()},
                }
                for d in batch
            ]

            embeddings = self.embedder.encode(texts, show_progress_bar=False).tolist()

            # Upsert (idempotent re-indexing)
            self.collection.upsert(
                ids=ids,
                documents=texts,
                embeddings=embeddings,
                metadatas=metadatas,
            )
            logger.debug(f"  Indexed batch {i//batch_size + 1}, docs {i}–{i+len(batch)}")

        logger.info(f"✅ Indexing complete. Total in store: {self.collection.count()}")

    def semantic_search(
        self,
        query: str,
        allowed_sources: list[str],
        top_k: int = 5,
    ) -> list[dict]:
        """
        Semantic similarity search, filtered to allowed data sources (RBAC).
        Returns list of result dicts with content + metadata.
        """
        if not allowed_sources:
            logger.warning("No accessible data sources - returning empty results")
            return []

        query_embedding = self.embedder.encode([query]).tolist()

        # ChromaDB where filter: source must be in allowed list
        where_filter = {"data_source": {"$in": allowed_sources}} if len(allowed_sources) > 1 else {"data_source": allowed_sources[0]}

        try:
            results = self.collection.query(
                query_embeddings=query_embedding,
                n_results=min(top_k, self.collection.count()),
                where=where_filter,
                include=["documents", "metadatas", "distances"],
            )
        except Exception as e:
            logger.error(f"ChromaDB query error: {e}")
            return []

        hits = []
        for doc, meta, dist in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            hits.append({
                "content": doc,
                "metadata": meta,
                "score": round(1 - dist, 4),  # cosine similarity
                "source": meta.get("filename", "unknown"),
                "data_source": meta.get("data_source", "unknown"),
            })

        return hits

    def get_stats(self) -> dict:
        return {
            "total_documents": self.collection.count(),
            "collection_name": self.COLLECTION_NAME,
            "persist_dir": self.persist_dir,
        }

    def reset(self):
        """Wipe and recreate the collection (use for fresh re-index)."""
        self.client.delete_collection(self.COLLECTION_NAME)
        self.collection = self.client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )
        logger.warning("Vector store reset - all data cleared")
