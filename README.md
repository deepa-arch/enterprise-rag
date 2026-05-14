# Enterprise RAG Pipeline

A production-grade Retrieval-Augmented Generation (RAG) system for enterprise data with RBAC, hybrid search, and grounded answer generation powered by Claude.

## Architecture

```
enterprise-rag/
├── config/                  # Settings & configuration
│   └── settings.py
├── data/                    # Enterprise datasets (generated)
│   ├── pdfs/                # Document files + metadata
│   ├── csv/                 # Structured data (employees, incidents, financials)
│   ├── json/                # Logs & audit trails
│   └── policies/            # Access policies & user-role mappings
├── src/
│   ├── ingestion/
│   │   ├── document_loader.py   # Multi-format loader (text, CSV, JSON)
│   │   └── vector_store.py      # ChromaDB embedding + indexing
│   ├── retrieval/
│   │   └── hybrid_retriever.py  # Semantic + BM25 + RRF fusion
│   ├── security/
│   │   ├── rbac.py              # Role-based access control
│   │   └── auth.py              # JWT authentication
│   ├── generation/
│   │   └── answer_generator.py  # Claude-powered grounded generation
│   └── api/
│       └── app.py               # FastAPI application
├── scripts/
│   └── generate_data.py     # Synthetic enterprise dataset generator
├── tests/
│   └── test_pipeline.py     # Integration tests
├── cli.py                   # Interactive CLI
├── main.py                  # API server entry point
├── requirements.txt
└── .env.example
```

## Quick Start

### 0. GitHub Setup (Optional)
If you want to host this on GitHub:

1. Create a new public repository at https://github.com/deepa-arch/enterprise-rag
2. Push the code:
   ```bash
   git remote add origin https://github.com/deepa-arch/enterprise-rag.git
   git push -u origin master
   ```

### 1. Prerequisites
- Python 3.11+
- An Anthropic API key ([get one here](https://console.anthropic.com))

### 2. Setup (Windows — D drive)

```bat
cd D:\
mkdir enterprise-rag-project
cd enterprise-rag-project

:: Copy all project files here, then:

python -m venv venv
venv\Scripts\activate

pip install -r requirements.txt
```

### 3. Configure

```bat
copy .env.example .env
:: Edit .env and add your ANTHROPIC_API_KEY
notepad .env
```

### 4. Generate synthetic datasets

```bat
python scripts/generate_data.py
```

This creates realistic enterprise data:
- 4 internal documents (HR handbook, security audit, infrastructure report, product roadmap)
- 3 CSV tables (employees, incidents, financials)
- 2 JSON log files (audit logs, system alerts)
- Access policies and user-role mappings

### 5. Index documents

```bat
:: Via CLI (auto-indexes on first run)
python cli.py

:: Or via API after starting the server
python main.py
:: Then POST to http://localhost:8000/admin/index with admin credentials
```

### 6. Query the system

#### Option A — Interactive CLI
```bat
python cli.py
```

#### Option B — REST API
```bat
python main.py
:: API available at http://localhost:8000
:: Docs at http://localhost:8000/docs
```

## Demo Users

| Email | Password | Roles | Can Access |
|-------|----------|-------|------------|
| alice.johnson@acme.com | finance123 | executive, finance_team | Finance reports, public docs |
| bob.chen@acme.com | eng123 | engineering, it_ops | Operational data, public docs |
| carol.white@acme.com | hr123 | hr_admin, hr_viewer | HR docs, employee data |
| david.kim@acme.com | sec123 | security_team, auditor | Security audits, finance |
| eve.martinez@acme.com | prod123 | product_team | Product roadmap, public docs |
| demo.user@acme.com | demo123 | * (admin) | Everything |

## API Reference

### Auth
```http
POST /auth/login
{"email": "alice.johnson@acme.com", "password": "finance123"}
→ {"access_token": "...", "token_type": "bearer"}

GET /auth/me
Authorization: Bearer <token>
→ {"email": ..., "roles": [...], "accessible_sources": [...]}
```

### Query
```http
POST /query
Authorization: Bearer <token>
{"query": "What was our revenue in Q4 2024?", "top_k": 5}

→ {
    "answer": "...",
    "sources": ["financials.csv", ...],
    "confidence": "HIGH",
    "context_used": 5,
    "accessible_sources": [...],
    "retrieved_chunks": [...]
  }
```

### Admin
```http
POST /admin/index                    # Re-index all documents
GET /admin/stats                     # Vector store statistics
```

## Core Requirements Checklist

| Requirement | Implementation |
|-------------|---------------|
| Multi-format data | `DocumentLoader` handles txt/pdf, CSV, JSON |
| Semantic search | ChromaDB + sentence-transformers |
| Keyword search | BM25Okapi via rank-bm25 |
| Hybrid search | Reciprocal Rank Fusion (RRF) |
| Query-aware routing | Keyword-based source routing in `HybridRetriever` |
| RBAC enforcement | `RBACManager` + policy JSON files |
| Grounded responses | Claude with strict system prompt |
| Source attribution | Citations in every answer |
| Hallucination control | Context-only generation with confidence scores |
| Explainability | Retrieval scores, source list, confidence indicator |

## Running Tests

```bat
pip install pytest
pytest tests/ -v
```
