"""CLI entry point for docs-standardizer."""

from pathlib import Path

import click
from rich.console import Console

from .config import load_config, get_api_key, USER_CONFIG_DIR, USER_CONFIG_FILE
from .fixer import Fixer
from .reporter import print_report, print_rules_table, print_summary
from .rules import FileReport
from .rules.formatting import FORMATTING_RULES
from .rules.metadata import METADATA_RULES
from .rules.voice import VOICE_RULES
from .scanner import discover_files

console = Console()


@click.command()
@click.argument("target", default=".", type=click.Path(exists=True))
@click.option("--fix", is_flag=True, help="Apply deterministic fixes automatically.")
@click.option("--ai", is_flag=True, help="Enable AI-powered fixes (requires API key).")
@click.option("--dry-run", is_flag=True, help="Show what would change without modifying files.")
@click.option("--verbose", "-v", is_flag=True, help="Show context for each violation.")
@click.option("--config", "config_path", type=click.Path(), help="Path to config file.")
@click.option("--rule", "rules_filter", multiple=True, help="Only check specific rule IDs.")
@click.option("--severity", type=click.Choice(["error", "warning", "info"]), help="Minimum severity to report.")
@click.option("--list-rules", is_flag=True, help="Show all available rules and exit.")
@click.option("--setup", is_flag=True, help="Configure API key for AI-powered fixes.")
@click.option("--no-confirm", is_flag=True, help="Skip confirmation prompts for AI fixes.")
def main(
    target: str,
    fix: bool,
    ai: bool,
    dry_run: bool,
    verbose: bool,
    config_path: str | None,
    rules_filter: tuple[str, ...],
    severity: str | None,
    list_rules: bool,
    setup: bool,
    no_confirm: bool,
) -> None:
    """Standardize documentation files — find and fix style issues at scale.

    TARGET is a file or directory to scan (defaults to current directory).

    \b
    Modes:
      docs-standardizer docs/           Lint only (free, no API key needed)
      docs-standardizer docs/ --fix     Apply deterministic fixes
      docs-standardizer docs/ --fix --ai  Apply all fixes including AI rewrites
      docs-standardizer docs/ --dry-run --ai  Preview AI fixes without applying
    """
    if setup:
        _run_setup()
        return

    if list_rules:
        print_rules_table()
        return

    # Load config
    cfg = load_config(Path(config_path) if config_path else None)
    file_types = cfg.get("file_types", ["*.md", "*.xml", "*.rst"])
    exclude = cfg.get("exclude", ["node_modules/**", ".git/**", "venv/**"])

    # Discover files
    target_path = Path(target)
    files = list(discover_files(target_path, file_types, exclude))

    if not files:
        console.print("[yellow]No documentation files found.[/yellow]")
        return

    console.print(f"[dim]Scanning {len(files)} file{'s' if len(files) != 1 else ''}...[/dim]\n")

    # Select rules
    all_rules = FORMATTING_RULES + VOICE_RULES + METADATA_RULES
    if rules_filter:
        all_rules = [r for r in all_rules if r.id in rules_filter]

    # Run checks
    reports: list[FileReport] = []
    for file_path in sorted(files):
        try:
            content = file_path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, PermissionError) as e:
            console.print(f"[red]Skipping {file_path}:[/red] {e}")
            continue

        report = FileReport(file_path=file_path)
        for rule in all_rules:
            violations = rule.check(content, file_path)
            # Filter by severity
            if severity:
                from .rules import Severity as Sev
                min_sev = Sev(severity)
                sev_order = {Sev.ERROR: 0, Sev.WARNING: 1, Sev.INFO: 2}
                violations = [v for v in violations if sev_order[v.severity] <= sev_order[min_sev]]
            report.violations.extend(violations)

        reports.append(report)
        print_report(report, verbose=verbose)

    # Apply fixes if requested
    deterministic_fixed = 0
    ai_fixed = 0

    if fix or dry_run:
        fixer = Fixer(confirm=not no_confirm, dry_run=dry_run)

        for report in reports:
            if report.violations:
                deterministic_fixed += fixer.apply_deterministic_fixes(report)

                if ai:
                    model = cfg.get("ai", {}).get("model", "claude-sonnet-4-20250514")
                    ai_fixed += fixer.apply_ai_fixes(report, model=model)

    # Print summary
    print_summary(reports, deterministic_fixed, ai_fixed)

    # Exit code
    total_errors = sum(r.error_count for r in reports)
    if total_errors > 0:
        raise SystemExit(1)


def _run_setup() -> None:
    """Interactive setup for API key configuration."""
    console.print("[bold]docs-standardizer setup[/bold]\n")
    console.print("AI-powered fixes require an Anthropic API key.")
    console.print("Get one at: [link]https://console.anthropic.com[/link]\n")

    existing = get_api_key()
    if existing:
        console.print("[green]API key already configured.[/green]")
        if not click.confirm("Replace it?"):
            return

    key = click.prompt("Anthropic API key", hide_input=True)

    USER_CONFIG_DIR.mkdir(parents=True, exist_ok=True)

    import yaml
    config = {}
    if USER_CONFIG_FILE.exists():
        with open(USER_CONFIG_FILE) as f:
            config = yaml.safe_load(f) or {}

    config["api_key"] = key

    with open(USER_CONFIG_FILE, "w") as f:
        yaml.dump(config, f)

    # Set restrictive permissions
    USER_CONFIG_FILE.chmod(0o600)

    console.print(f"\n[green]Saved to {USER_CONFIG_FILE}[/green]")
    console.print("You can now use --ai for AI-powered fixes.")
