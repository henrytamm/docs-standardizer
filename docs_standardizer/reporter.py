"""Output formatting and reporting."""

from pathlib import Path

from rich.console import Console
from rich.table import Table

from .rules import FileReport, FixType, Severity

console = Console()

SEVERITY_COLORS = {
    Severity.ERROR: "red",
    Severity.WARNING: "yellow",
    Severity.INFO: "blue",
}

SEVERITY_ICONS = {
    Severity.ERROR: "x",
    Severity.WARNING: "!",
    Severity.INFO: "i",
}


def print_report(report: FileReport, verbose: bool = False) -> None:
    """Print violations for a single file."""
    if not report.violations:
        return

    rel_path = _relative_path(report.file_path)
    console.print(f"\n[bold]{rel_path}[/bold]")

    for v in sorted(report.violations, key=lambda x: x.line_num):
        color = SEVERITY_COLORS[v.severity]
        icon = SEVERITY_ICONS[v.severity]
        fix_marker = " [dim](auto-fix)[/dim]" if v.fix_type == FixType.DETERMINISTIC and v.suggested_fix else ""
        ai_marker = " [dim](ai-fix)[/dim]" if v.fix_type == FixType.AI_REQUIRED else ""

        console.print(
            f"  {v.line_num}:{v.column}  [{color}]{icon} {v.severity.value:7s}[/{color}]  "
            f"[dim]{v.rule_id}[/dim]  {v.message}{fix_marker}{ai_marker}"
        )

        if verbose and v.context:
            console.print(f"           [dim]{v.context}[/dim]")


def print_summary(
    reports: list[FileReport],
    deterministic_fixed: int = 0,
    ai_fixed: int = 0,
) -> None:
    """Print the final summary table."""
    total_violations = sum(len(r.violations) for r in reports)
    total_errors = sum(r.error_count for r in reports)
    total_warnings = sum(r.warning_count for r in reports)
    total_info = total_violations - total_errors - total_warnings
    files_with_issues = sum(1 for r in reports if r.violations)
    total_auto_fixable = sum(len(r.deterministic_fixes) for r in reports)
    total_ai_fixable = sum(len(r.ai_fixes) for r in reports)

    console.print("\n" + "=" * 50)

    if total_violations == 0:
        console.print("[green]All files pass. No issues found.[/green]")
        return

    # Summary line
    parts = []
    if total_errors:
        parts.append(f"[red]{total_errors} error{'s' if total_errors != 1 else ''}[/red]")
    if total_warnings:
        parts.append(f"[yellow]{total_warnings} warning{'s' if total_warnings != 1 else ''}[/yellow]")
    if total_info:
        parts.append(f"[blue]{total_info} info[/blue]")

    console.print(
        f"[bold]{total_violations} problem{'s' if total_violations != 1 else ''}[/bold] "
        f"({', '.join(parts)}) in {files_with_issues} file{'s' if files_with_issues != 1 else ''}"
    )

    # Fix summary
    if deterministic_fixed or ai_fixed:
        console.print(
            f"\n[green]Fixed:[/green] {deterministic_fixed} deterministic + {ai_fixed} AI = "
            f"{deterministic_fixed + ai_fixed} total"
        )

    remaining_auto = total_auto_fixable - deterministic_fixed
    remaining_ai = total_ai_fixable - ai_fixed

    if remaining_auto > 0:
        console.print(
            f"[dim]Run with --fix to auto-apply {remaining_auto} deterministic fix{'es' if remaining_auto != 1 else ''}[/dim]"
        )
    if remaining_ai > 0:
        console.print(
            f"[dim]Run with --fix --ai to apply {remaining_ai} AI-powered fix{'es' if remaining_ai != 1 else ''} (requires API key)[/dim]"
        )


def print_rules_table() -> None:
    """Display all available rules in a table."""
    from .rules.formatting import FORMATTING_RULES
    from .rules.metadata import METADATA_RULES
    from .rules.voice import VOICE_RULES

    table = Table(title="Available Rules")
    table.add_column("ID", style="cyan")
    table.add_column("Name", style="bold")
    table.add_column("Severity", style="yellow")
    table.add_column("Fix Type")
    table.add_column("Description")

    all_rules = FORMATTING_RULES + VOICE_RULES + METADATA_RULES

    for rule in all_rules:
        # Determine fix type from a sample — check rule category
        if rule in VOICE_RULES and rule.id not in ("DS013", "DS014"):
            fix_type = "AI"
        else:
            fix_type = "Auto"

        color = SEVERITY_COLORS.get(rule.severity, "white")
        table.add_row(
            rule.id,
            rule.name,
            f"[{color}]{rule.severity.value}[/{color}]",
            fix_type,
            rule.description,
        )

    console.print(table)


def _relative_path(path: Path) -> str:
    """Show path relative to cwd when possible."""
    try:
        return str(path.relative_to(Path.cwd()))
    except ValueError:
        return str(path)
