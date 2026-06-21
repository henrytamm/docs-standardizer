"""AI-powered fixer — rewrites flagged text using LLM when deterministic fixes aren't enough."""

from pathlib import Path

from rich.console import Console
from rich.prompt import Confirm

from .config import get_api_key
from .rules import FileReport, FixType, Violation

console = Console()


class Fixer:
    """Applies fixes to documentation files.

    Deterministic fixes are applied directly (regex replacements).
    AI fixes call the Anthropic API for intelligent rewrites.
    """

    def __init__(self, confirm: bool = True, dry_run: bool = False):
        self.confirm = confirm
        self.dry_run = dry_run
        self._client = None
        self._ai_available = False
        self._setup_ai()

    def _setup_ai(self) -> None:
        """Initialize AI client if API key is available."""
        api_key = get_api_key()
        if not api_key:
            return

        try:
            import anthropic
            self._client = anthropic.Anthropic(api_key=api_key)
            self._ai_available = True
        except ImportError:
            console.print(
                "[yellow]Warning:[/yellow] Install 'anthropic' package for AI fixes: "
                "pip install docs-standardizer[ai]"
            )

    @property
    def ai_available(self) -> bool:
        return self._ai_available

    def apply_deterministic_fixes(self, report: FileReport) -> int:
        """Apply all deterministic (regex-based) fixes to a file.

        Returns the number of fixes applied.
        """
        fixes = report.deterministic_fixes
        if not fixes:
            return 0

        content = report.file_path.read_text(encoding="utf-8")
        applied = 0

        for fix in fixes:
            if fix.original_text and fix.suggested_fix:
                new_content = content.replace(fix.original_text, fix.suggested_fix, 1)
                if new_content != content:
                    content = new_content
                    applied += 1

        if applied > 0 and not self.dry_run:
            report.file_path.write_text(content, encoding="utf-8")

        return applied

    def apply_ai_fixes(self, report: FileReport, model: str = "claude-sonnet-4-20250514") -> int:
        """Use AI to rewrite lines with voice/style violations.

        Groups violations by proximity to minimize API calls.
        Returns the number of fixes applied.
        """
        if not self._ai_available:
            console.print(
                "[yellow]Skipping AI fixes:[/yellow] No API key configured. "
                "Set ANTHROPIC_API_KEY or run: docs-standardizer --setup"
            )
            return 0

        ai_violations = report.ai_fixes
        if not ai_violations:
            return 0

        content = report.file_path.read_text(encoding="utf-8")
        lines = content.splitlines()
        applied = 0

        # Group violations by line to batch rewrites
        violations_by_line: dict[int, list[Violation]] = {}
        for v in ai_violations:
            violations_by_line.setdefault(v.line_num, []).append(v)

        for line_num, violations in sorted(violations_by_line.items()):
            if line_num > len(lines):
                continue

            original_line = lines[line_num - 1]
            issues = "\n".join(f"- {v.message}" for v in violations)

            rewritten = self._rewrite_line(original_line, issues, model)

            if rewritten and rewritten != original_line:
                if self.dry_run:
                    console.print(f"\n  [dim]Line {line_num}:[/dim]")
                    console.print(f"  [red]- {original_line.strip()}[/red]")
                    console.print(f"  [green]+ {rewritten.strip()}[/green]")
                    applied += 1
                elif self.confirm:
                    console.print(f"\n  [dim]Line {line_num}:[/dim]")
                    console.print(f"  [red]- {original_line.strip()}[/red]")
                    console.print(f"  [green]+ {rewritten.strip()}[/green]")
                    if Confirm.ask("  Apply this fix?"):
                        lines[line_num - 1] = rewritten
                        applied += 1
                else:
                    lines[line_num - 1] = rewritten
                    applied += 1

        if applied > 0 and not self.dry_run:
            report.file_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

        return applied

    def _rewrite_line(self, line: str, issues: str, model: str) -> str | None:
        """Ask the AI to rewrite a single line fixing the listed issues."""
        if not self._client:
            return None

        prompt = f"""Rewrite ONLY this line of documentation to fix the listed issues.
Keep the same meaning and technical content. Preserve indentation and markup.
Return ONLY the rewritten line — no explanation, no quotes, no prefix.

Original line:
{line}

Issues to fix:
{issues}

Rewritten line:"""

        try:
            response = self._client.messages.create(
                model=model,
                max_tokens=256,
                messages=[{"role": "user", "content": prompt}],
            )
            return response.content[0].text.strip()
        except Exception as e:
            console.print(f"  [red]AI error:[/red] {e}")
            return None
