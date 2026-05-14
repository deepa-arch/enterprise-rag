#!/usr/bin/env python3
"""
Enterprise RAG CLI - Interactive command-line interface.
Use this to query the system without running the full API server.

Usage:
    python cli.py
"""

import sys
import json
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from loguru import logger
logger.remove()
logger.add(sys.stderr, level="WARNING")  # quiet in CLI mode

from config.settings import settings
from src.security.rbac import RBACManager
from src.ingestion.document_loader import DocumentLoader
from src.ingestion.vector_store import VectorStore
from src.retrieval.hybrid_retriever import HybridRetriever
from src.generation.answer_generator import AnswerGenerator
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import print as rprint

console = Console()

DEMO_USERS = {
    "1": ("alice.johnson@acme.com", "Finance Executive"),
    "2": ("bob.chen@acme.com", "Engineering / IT Ops"),
    "3": ("carol.white@acme.com", "HR Admin"),
    "4": ("david.kim@acme.com", "Security Analyst"),
    "5": ("eve.martinez@acme.com", "Product Manager"),
    "6": ("demo.user@acme.com", "Admin (full access)"),
}


def select_user() -> str:
    console.print(Panel("[bold cyan]Enterprise RAG Assistant[/bold cyan]\nSelect your user profile:", title="Login"))
    for k, (email, role) in DEMO_USERS.items():
        console.print(f"  [{k}] {role:30s} ({email})")
    choice = console.input("\nEnter number [1-6]: ").strip()
    email, role = DEMO_USERS.get(choice, DEMO_USERS["6"])
    console.print(f"\n✅ Logged in as: [bold]{email}[/bold] ({role})\n")
    return email


def show_accessible_sources(rbac: RBACManager, user_email: str):
    sources = rbac.get_all_accessible_sources(user_email)
    table = Table(title="Your Accessible Data Sources", show_header=True)
    table.add_column("Data Source", style="cyan")
    table.add_column("Sensitivity")
    for s in sources:
        sens = rbac.get_source_sensitivity(s)
        color = {"public": "green", "internal": "yellow", "confidential": "red", "restricted": "magenta"}.get(sens, "white")
        table.add_row(s, f"[{color}]{sens}[/{color}]")
    console.print(table)


def run_query(query: str, user_email: str, retriever: HybridRetriever, generator: AnswerGenerator):
    console.print(f"\n[dim]Retrieving context...[/dim]")
    docs = retriever.retrieve(query, user_email)

    if not docs:
        console.print("[yellow]No relevant documents found for your query with your current access level.[/yellow]")
        return

    console.print(f"[dim]Found {len(docs)} relevant chunks. Generating answer...[/dim]\n")
    result = generator.generate(query, docs, user_email)

    # Display answer
    console.print(Panel(
        result["answer"],
        title=f"[bold green]Answer[/bold green] | Confidence: [bold]{result['confidence']}[/bold]",
        border_style="green",
    ))

    # Display sources
    if result["sources"]:
        console.print("\n[bold]Sources:[/bold]")
        for s in result["sources"]:
            console.print(f"  • {s}")

    # Show retrieved chunks summary
    console.print(f"\n[dim]Retrieved {result['context_used']} context chunks[/dim]")


def main():
    console.print("\n[bold cyan]═══ Enterprise RAG System ═══[/bold cyan]\n")

    # Initialize services
    with console.status("Initializing RAG pipeline..."):
        rbac = RBACManager(settings.POLICIES_DIR)
        vs = VectorStore(settings.CHROMA_PERSIST_DIR, settings.EMBEDDING_MODEL)
        retriever = HybridRetriever(vs, rbac)
        generator = AnswerGenerator()

    # Check if vector store has data
    stats = vs.get_stats()
    if stats["total_documents"] == 0:
        console.print("[yellow]⚠ Vector store is empty! Indexing documents first...[/yellow]")
        loader = DocumentLoader(settings.DATA_DIR)
        docs = loader.load_all()
        if not docs:
            console.print("[red]❌ No documents found. Run: python scripts/generate_data.py[/red]")
            return
        vs.index_documents(docs)
        console.print(f"[green]✅ Indexed {len(docs)} document chunks[/green]\n")
    else:
        console.print(f"[green]✅ Vector store ready ({stats['total_documents']} chunks)[/green]\n")

    # Select user
    user_email = select_user()
    show_accessible_sources(rbac, user_email)

    # Query loop
    console.print("\n[bold]Type your question (or 'quit' to exit, 'switch' to change user):[/bold]\n")

    while True:
        try:
            query = console.input("[bold cyan]You:[/bold cyan] ").strip()
        except (KeyboardInterrupt, EOFError):
            break

        if not query:
            continue
        if query.lower() in ("quit", "exit", "q"):
            break
        if query.lower() == "switch":
            user_email = select_user()
            show_accessible_sources(rbac, user_email)
            continue

        run_query(query, user_email, retriever, generator)
        console.print()

    console.print("\n[dim]Goodbye![/dim]")


if __name__ == "__main__":
    main()
