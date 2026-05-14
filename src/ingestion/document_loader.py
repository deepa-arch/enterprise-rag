# src/ingestion/document_loader.py
"""
Multi-format document ingestion pipeline.
Handles: text/PDF documents, CSV data, JSON logs, with metadata extraction.
"""

import json
import csv
import os
from pathlib import Path
from typing import Iterator
from dataclasses import dataclass, field
from loguru import logger


@dataclass
class Document:
    """Represents a loaded, chunked document ready for embedding."""
    doc_id: str
    content: str
    source_type: str          # "document", "csv", "json"
    data_source: str          # RBAC key e.g. "OPERATIONAL_DATA"
    filename: str
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "doc_id": self.doc_id,
            "content": self.content,
            "source_type": self.source_type,
            "data_source": self.data_source,
            "filename": self.filename,
            **self.metadata,
        }


# Map filenames → RBAC data source keys
FILENAME_TO_SOURCE = {
    "employees.csv": "EMPLOYEE_DATA",
    "financials.csv": "FINANCE_REPORTS",
    "incidents.csv": "OPERATIONAL_DATA",
    "audit_logs.json": "OPERATIONAL_DATA",
    "system_alerts.json": "OPERATIONAL_DATA",
    "access_policies.json": "PUBLIC_DOCS",
    "user_roles.json": "PUBLIC_DOCS",
    "Security_Audit_Report_2024.txt": "SECURITY_AUDIT",
    "Q4_2024_Infrastructure_Report.txt": "OPERATIONAL_DATA",
    "Employee_Handbook_2024.txt": "PUBLIC_DOCS",
    "Product_Roadmap_2025.txt": "PRODUCT_ROADMAP",
}


def _chunk_text(text: str, chunk_size: int = 600, overlap: int = 100) -> list[str]:
    """Split text into overlapping chunks."""
    words = text.split()
    chunks = []
    i = 0
    while i < len(words):
        chunk = " ".join(words[i : i + chunk_size])
        chunks.append(chunk)
        i += chunk_size - overlap
    return [c for c in chunks if len(c.strip()) > 50]


class DocumentLoader:
    def __init__(self, data_dir: str = "./data"):
        self.data_dir = Path(data_dir)

    # ── Public API ────────────────────────────────────────────────────────────

    def load_all(self) -> list[Document]:
        """Load all data sources and return flat list of Documents."""
        docs = []
        docs.extend(self._load_text_documents())
        docs.extend(self._load_csv_files())
        docs.extend(self._load_json_files())
        logger.info(f"Loaded {len(docs)} document chunks total")
        return docs

    # ── Text/PDF documents ────────────────────────────────────────────────────

    def _load_text_documents(self) -> list[Document]:
        docs = []
        pdf_dir = self.data_dir / "pdfs"
        if not pdf_dir.exists():
            return docs

        for txt_file in pdf_dir.glob("*.txt"):
            meta_file = Path(str(txt_file) + ".meta.json")
            metadata = {}
            if meta_file.exists():
                with open(meta_file) as f:
                    metadata = json.load(f)

            with open(txt_file) as f:
                full_text = f.read()

            data_source = FILENAME_TO_SOURCE.get(txt_file.name, "PUBLIC_DOCS")
            chunks = _chunk_text(full_text)

            for i, chunk in enumerate(chunks):
                docs.append(Document(
                    doc_id=f"{txt_file.stem}_chunk_{i}",
                    content=chunk,
                    source_type="document",
                    data_source=data_source,
                    filename=txt_file.name,
                    metadata={
                        "title": metadata.get("title", txt_file.stem),
                        "department": metadata.get("department", "Unknown"),
                        "chunk_index": i,
                        "total_chunks": len(chunks),
                    },
                ))

        logger.info(f"Loaded {len(docs)} text document chunks")
        return docs

    # ── CSV / Structured data ─────────────────────────────────────────────────

    def _load_csv_files(self) -> list[Document]:
        docs = []
        csv_dir = self.data_dir / "csv"
        if not csv_dir.exists():
            return docs

        for csv_file in csv_dir.glob("*.csv"):
            data_source = FILENAME_TO_SOURCE.get(csv_file.name, "OPERATIONAL_DATA")
            rows = []
            with open(csv_file, newline="") as f:
                reader = csv.DictReader(f)
                rows = list(reader)

            if not rows:
                continue

            # Convert rows to natural language chunks (every N rows = 1 chunk)
            chunk_size = 10
            for i in range(0, len(rows), chunk_size):
                batch = rows[i : i + chunk_size]
                lines = [f"Table: {csv_file.stem}"]
                lines.append("Columns: " + ", ".join(batch[0].keys()))
                for row in batch:
                    lines.append(" | ".join(f"{k}: {v}" for k, v in row.items() if v))
                content = "\n".join(lines)

                docs.append(Document(
                    doc_id=f"{csv_file.stem}_rows_{i}_{i+chunk_size}",
                    content=content,
                    source_type="csv",
                    data_source=data_source,
                    filename=csv_file.name,
                    metadata={
                        "table": csv_file.stem,
                        "row_start": i,
                        "row_end": i + len(batch),
                        "total_rows": len(rows),
                    },
                ))

        logger.info(f"Loaded {len(docs)} CSV chunks")
        return docs

    # ── JSON logs ─────────────────────────────────────────────────────────────

    def _load_json_files(self) -> list[Document]:
        docs = []
        json_dir = self.data_dir / "json"
        if not json_dir.exists():
            return docs

        for json_file in json_dir.glob("*.json"):
            data_source = FILENAME_TO_SOURCE.get(json_file.name, "OPERATIONAL_DATA")
            with open(json_file) as f:
                data = json.load(f)

            if not isinstance(data, list):
                data = [data]

            chunk_size = 5
            for i in range(0, len(data), chunk_size):
                batch = data[i : i + chunk_size]
                content = f"Source: {json_file.stem}\n"
                content += json.dumps(batch, indent=2, default=str)

                docs.append(Document(
                    doc_id=f"{json_file.stem}_entries_{i}_{i+chunk_size}",
                    content=content,
                    source_type="json",
                    data_source=data_source,
                    filename=json_file.name,
                    metadata={
                        "log_source": json_file.stem,
                        "entry_start": i,
                        "entry_end": i + len(batch),
                    },
                ))

        logger.info(f"Loaded {len(docs)} JSON log chunks")
        return docs
