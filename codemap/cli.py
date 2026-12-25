import typer
from rich.console import Console
from rich.table import Table

from .db import connect
from .indexer import index_repo
from .navigation import find_symbol, get_impact, get_usages
from .search import search as run_search

app = typer.Typer(add_completion=False, help="CodeMap — Semantic Source-Code Navigator")
console = Console()
DEFAULT_DB = ".codemap.db"


def _doc_or_sig(row):
    doc = (row["docstring"] or "").strip()
    if doc:
        return doc.splitlines()[0][:100]
    return (row["signature"] or "")[:100]


@app.command()
def index(
    path: str = typer.Argument(".", help="Repository root to index"),
    db: str = typer.Option(DEFAULT_DB, "--db", help="SQLite database path"),
    embed: bool = typer.Option(True, "--embed/--no-embed", help="Compute embeddings"),
):
    """Index a Python repository into SQLite."""
    try:
        stats = index_repo(path, db, embed=embed)
    except FileNotFoundError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(1)
    console.print(
        f"[green]Indexed {stats['files']} files, {stats['symbols']} symbols, "
        f"{stats['edges']} call edges → {db}[/green]"
    )


@app.command()
def search(
    query: str = typer.Argument(..., help="Search query"),
    limit: int = typer.Option(10, "--limit", "-n"),
    mode: str = typer.Option("hybrid", "--mode", help="lexical | semantic | hybrid"),
    db: str = typer.Option(DEFAULT_DB, "--db"),
):
    """Search indexed symbols."""
    if mode not in ("lexical", "semantic", "hybrid"):
        console.print(f"[red]Invalid mode: {mode}[/red]")
        raise typer.Exit(1)

    conn = connect(db)
    results = run_search(conn, query, mode=mode, limit=limit)
    conn.close()

    if not results:
        console.print("[yellow]No matches.[/yellow]")
        return

    table = Table(title=f"Search ({mode}): {query}")
    table.add_column("#", justify="right")
    table.add_column("Symbol", style="cyan")
    table.add_column("Kind")
    table.add_column("Location", style="green")
    table.add_column("Doc / signature", overflow="fold")

    for i, r in enumerate(results, 1):
        table.add_row(
            str(i),
            r["qualname"],
            r["kind"],
            f'{r["path"]}:{r["start_line"]}',
            _doc_or_sig(r),
        )
    console.print(table)


@app.command()
def show(
    symbol: str = typer.Argument(..., help="Symbol name or qualname"),
    full: bool = typer.Option(False, "--full", help="Show full source code"),
    db: str = typer.Option(DEFAULT_DB, "--db"),
):
    """Show a symbol (skeleton by default, --full for source)."""
    conn = connect(db)
    row = find_symbol(conn, symbol)
    conn.close()

    if not row:
        console.print(f"[red]Symbol not found: {symbol}[/red]")
        raise typer.Exit(1)

    console.print(
        f'[cyan]{row["qualname"]}[/cyan]  '
        f'[green]{row["path"]}:{row["start_line"]}-{row["end_line"]}[/green]'
    )
    console.print(f'[bold]{row["signature"]}[/bold]')
    if row["docstring"]:
        console.print("\n" + row["docstring"])
    if full:
        console.print("\n" + (row["source"] or ""))


@app.command()
def usages(
    symbol: str = typer.Argument(..., help="Symbol name or qualname"),
    limit: int = typer.Option(30, "--limit", "-n"),
    no_tests: bool = typer.Option(False, "--no-tests", help="Hide test callers"),
    db: str = typer.Option(DEFAULT_DB, "--db"),
):
    """Find probable call sites of a symbol."""
    conn = connect(db)
    rows = get_usages(conn, symbol, limit, include_tests=not no_tests)
    conn.close()

    if not rows:
        console.print(f"[yellow]No usages found for {symbol}.[/yellow]")
        return

    table = Table(title=f"Probable usages of {symbol}")
    table.add_column("Caller", style="cyan")
    table.add_column("Location", style="green")
    table.add_column("Call", overflow="fold")

    for r in rows:
        table.add_row(r["src_qualname"], f'{r["path"]}:{r["line"]}', r["dst_name"])
    console.print(table)


@app.command()
def impact(
    symbol: str = typer.Argument(..., help="Symbol name or qualname"),
    depth: int = typer.Option(2, "--depth", "-d", help="Max BFS depth"),
    no_tests: bool = typer.Option(False, "--no-tests", help="Hide test callers"),
    db: str = typer.Option(DEFAULT_DB, "--db"),
):
    """Transitive callers (blast radius) with test detection."""
    conn = connect(db)
    target, levels = get_impact(conn, symbol, depth, include_tests=not no_tests)
    conn.close()

    if target:
        console.print(
            f'[cyan]Target:[/cyan] {target["qualname"]}  '
            f'[green]{target["path"]}:{target["start_line"]}[/green]'
        )

    if not levels:
        console.print("[yellow]No callers found.[/yellow]")
        return

    for d, rows in levels:
        label = "Direct callers" if d == 1 else f"Indirect callers (depth {d})"
        console.print(f"\n[bold]{label}[/bold]")
        for r in rows:
            is_test = "test" in r["path"].lower() or r["name"].startswith("test_")
            tag = " [magenta](test)[/magenta]" if is_test else ""
            console.print(f'  - {r["qualname"]}  [green]{r["path"]}[/green]{tag}')


if __name__ == "__main__":
    app()
