"""Notes MCP server: search and read a local folder of Markdown notes."""

import os
from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

mcp = MCPServer("Notes")

MAX_SNIPPET_CHARS = 200


DEFAULT_NOTES_DIR = Path(__file__).parent / "Sample notes"


def _notes_root() -> Path:
    raw = os.environ.get("NOTES_DIR")
    root = Path(raw).expanduser().resolve() if raw else DEFAULT_NOTES_DIR.resolve()
    if not root.is_dir():
        raise ToolError(
            f"Notes folder not found: {root}. "
            "Set NOTES_DIR to a folder that contains Markdown notes."
        )
    return root


def _title(note: Path) -> str:
    text = note.read_text(encoding="utf-8", errors="replace")
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return note.stem


@mcp.tool()
def list_notes() -> list[dict[str, str]]:
    """List every Markdown note in the notes folder, with its path and title."""
    root = _notes_root()
    return [
        {"path": note.relative_to(root).as_posix(), "title": _title(note)}
        for note in sorted(root.rglob("*.md"))
    ]


@mcp.tool()
def search_notes(query: str, max_results: int = 5) -> list[dict[str, str | int]]:
    """Search notes for a keyword (case-insensitive).

    Returns up to max_results notes. Each result has the note's path, the line
    number of its first match, and a short snippet of that line.
    """
    if not query.strip():
        raise ToolError("query must not be empty.")
    if not 1 <= max_results <= 20:
        raise ToolError("max_results must be between 1 and 20.")

    root = _notes_root()
    needle = query.lower()
    results: list[dict[str, str | int]] = []
    for note in sorted(root.rglob("*.md")):
        text = note.read_text(encoding="utf-8", errors="replace")
        for number, line in enumerate(text.splitlines(), start=1):
            if needle in line.lower():
                results.append(
                    {
                        "path": note.relative_to(root).as_posix(),
                        "line": number,
                        "snippet": line.strip()[:MAX_SNIPPET_CHARS],
                    }
                )
                break
        if len(results) >= max_results:
            break
    return results


@mcp.tool()
def read_note(path: str) -> str:
    """Read the full text of one note.

    path is relative to the notes folder, exactly as returned by list_notes
    or search_notes (for example "ideas/agent-evals.md").
    """
    root = _notes_root()
    target = (root / path).resolve()
    if not target.is_relative_to(root):
        raise ToolError("path must stay inside the notes folder.")
    if target.suffix != ".md" or not target.is_file():
        raise ToolError(f"Note not found: {path}")
    return target.read_text(encoding="utf-8", errors="replace")


if __name__ == "__main__":
    mcp.run()