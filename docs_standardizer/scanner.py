"""File discovery and filtering."""

from pathlib import Path
from typing import Generator

from rich.console import Console

console = Console()


def discover_files(
    target: Path,
    file_types: list[str],
    exclude: list[str],
) -> Generator[Path, None, None]:
    """Find all documentation files matching the configured patterns.

    Args:
        target: Directory to scan (or single file).
        file_types: Glob patterns to include (e.g., ["*.md", "*.xml"]).
        exclude: Glob patterns to exclude (e.g., ["node_modules/**"]).

    Yields:
        Path objects for each matching file.
    """
    if target.is_file():
        yield target
        return

    if not target.is_dir():
        console.print(f"[red]Error:[/red] {target} is not a file or directory.")
        return

    for pattern in file_types:
        for path in target.rglob(pattern):
            if not _is_excluded(path, target, exclude):
                yield path


def _is_excluded(path: Path, base: Path, exclude_patterns: list[str]) -> bool:
    """Check if a path matches any exclusion pattern."""
    relative = path.relative_to(base)
    for pattern in exclude_patterns:
        if relative.match(pattern):
            return True
    return False
