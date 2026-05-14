# src/api/app.py
"""
Enterprise RAG API — FastAPI application.
"""

from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from loguru import logger
import sys

from config.settings import settings
from src.security.auth import authenticate_user, create_access_token, get_current_user, TokenData, Token
from src.security.rbac import RBACManager
from src.ingestion.document_loader import DocumentLoader
from src.ingestion.vector_store import VectorStore
from src.retrieval.hybrid_retriever import HybridRetriever
from src.generation.answer_generator import AnswerGenerator

# ── Logging ───────────────────────────────────────────────────────────────────
logger.remove()
logger.add(sys.stderr, level=settings.LOG_LEVEL, colorize=True,
           format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | {message}")

# ── App ────────────────────────────────────────────────────────────────────────
app = FastAPI(
    title=settings.APP_NAME,
    description="Production-grade RAG pipeline with RBAC, hybrid search, and grounded generation",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Shared services (initialized at startup) ───────────────────────────────────
_rbac: RBACManager | None = None
_vector_store: VectorStore | None = None
_retriever: HybridRetriever | None = None
_generator: AnswerGenerator | None = None


@app.on_event("startup")
async def startup():
    global _rbac, _vector_store, _retriever, _generator
    logger.info("Starting Enterprise RAG pipeline...")
    _rbac = RBACManager(settings.POLICIES_DIR)
    _vector_store = VectorStore(settings.CHROMA_PERSIST_DIR, settings.EMBEDDING_MODEL)
    _retriever = HybridRetriever(_vector_store, _rbac, top_k=settings.TOP_K_RESULTS)
    _generator = AnswerGenerator()
    logger.info("✅ All services initialized")


# ── Request / Response models ──────────────────────────────────────────────────
class LoginRequest(BaseModel):
    email: str
    password: str


class QueryRequest(BaseModel):
    query: str
    top_k: int = 5


class QueryResponse(BaseModel):
    query: str
    answer: str
    sources: list[str]
    confidence: str
    context_used: int
    accessible_sources: list[str]
    retrieved_chunks: list[dict] = []


class IndexRequest(BaseModel):
    reset: bool = False


# ── Auth endpoints ─────────────────────────────────────────────────────────────
@app.post("/auth/login", response_model=Token, tags=["Auth"])
def login(req: LoginRequest):
    """Authenticate and receive a JWT token."""
    user = authenticate_user(req.email, req.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_access_token(user["email"], user["roles"])
    return Token(access_token=token)


@app.get("/auth/me", tags=["Auth"])
def me(current_user: TokenData = Depends(get_current_user)):
    """Return current user info and their accessible data sources."""
    accessible = _rbac.get_all_accessible_sources(current_user.email)
    return {
        "email": current_user.email,
        "roles": current_user.roles,
        "accessible_sources": accessible,
    }


# ── Query endpoint ─────────────────────────────────────────────────────────────
@app.post("/query", response_model=QueryResponse, tags=["RAG"])
def query(req: QueryRequest, current_user: TokenData = Depends(get_current_user)):
    """
    Main RAG query endpoint.
    Retrieves relevant context (RBAC-filtered) and generates a grounded answer.
    """
    logger.info(f"Query from {current_user.email}: '{req.query[:80]}'")

    accessible = _rbac.get_all_accessible_sources(current_user.email)

    # Retrieve
    docs = _retriever.retrieve(req.query, current_user.email, top_k=req.top_k)

    # Generate
    result = _generator.generate(req.query, docs, current_user.email)

    # Strip raw content from response chunks (return metadata only)
    chunks_summary = [
        {
            "source": d.get("source"),
            "data_source": d.get("data_source"),
            "score": d.get("score") or d.get("rrf_score"),
        }
        for d in docs
    ]

    return QueryResponse(
        query=req.query,
        answer=result["answer"],
        sources=result["sources"],
        confidence=result["confidence"],
        context_used=result["context_used"],
        accessible_sources=accessible,
        retrieved_chunks=chunks_summary,
    )


# ── Admin / Indexing ───────────────────────────────────────────────────────────
@app.post("/admin/index", tags=["Admin"])
def index_documents(req: IndexRequest, current_user: TokenData = Depends(get_current_user)):
    """(Re)index all enterprise documents. Requires admin role."""
    if "*" not in current_user.roles:
        raise HTTPException(status_code=403, detail="Admin access required")

    if req.reset:
        _vector_store.reset()

    loader = DocumentLoader(settings.DATA_DIR)
    docs = loader.load_all()
    _vector_store.index_documents(docs)

    return {"status": "ok", "indexed": len(docs), "reset": req.reset}


@app.get("/admin/stats", tags=["Admin"])
def stats(current_user: TokenData = Depends(get_current_user)):
    """Return vector store stats."""
    return _vector_store.get_stats()


# ── Health ─────────────────────────────────────────────────────────────────────
@app.get("/health", tags=["System"])
def health():
    return {"status": "healthy", "service": settings.APP_NAME}
