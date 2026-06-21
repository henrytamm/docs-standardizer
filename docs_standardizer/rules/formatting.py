"""Formatting and structure rules — deterministic checks."""

import re
from pathlib import Path

from . import FixType, Severity, Violation


class DoubledWords:
    """Detect repeated words (e.g., 'the the')."""
    id = "DS001"
    name = "no-doubled-words"
    description = "Catches repeated adjacent words."
    severity = Severity.ERROR

    PATTERN = re.compile(r"\b(\w+)\s+\1\b", re.IGNORECASE)

    def check(self, content: str, file_path: Path) -> list[Violation]:
        violations = []
        for i, line in enumerate(content.splitlines(), 1):
            for match in self.PATTERN.finditer(line):
                word = match.group(1)
                violations.append(Violation(
                    rule_id=self.id,
                    rule_name=self.name,
                    file_path=file_path,
                    line_num=i,
                    column=match.start() + 1,
                    message=f"Doubled word: '{word} {word}'",
                    severity=self.severity,
                    fix_type=FixType.DETERMINISTIC,
                    original_text=match.group(0),
                    suggested_fix=word,
                    context=line.strip(),
                ))
        return violations


class TrailingWhitespace:
    """Detect trailing whitespace on lines."""
    id = "DS002"
    name = "no-trailing-whitespace"
    description = "Lines should not end with trailing spaces or tabs."
    severity = Severity.WARNING

    PATTERN = re.compile(r"[ \t]+$")

    def check(self, content: str, file_path: Path) -> list[Violation]:
        violations = []
        for i, line in enumerate(content.splitlines(), 1):
            match = self.PATTERN.search(line)
            if match:
                violations.append(Violation(
                    rule_id=self.id,
                    rule_name=self.name,
                    file_path=file_path,
                    line_num=i,
                    column=match.start() + 1,
                    message="Trailing whitespace",
                    severity=self.severity,
                    fix_type=FixType.DETERMINISTIC,
                    original_text=line,
                    suggested_fix=line.rstrip(),
                    context=line.strip(),
                ))
        return violations


class InconsistentHeadings:
    """Detect inconsistent heading styles in Markdown."""
    id = "DS003"
    name = "consistent-headings"
    description = "Headings should use consistent ATX style (# prefix)."
    severity = Severity.WARNING

    # Setext-style headings (underlined with === or ---)
    SETEXT_PATTERN = re.compile(r"^(={3,}|-{3,})$")

    def check(self, content: str, file_path: Path) -> list[Violation]:
        if file_path.suffix not in (".md", ".markdown"):
            return []

        violations = []
        lines = content.splitlines()
        for i, line in enumerate(lines, 1):
            if self.SETEXT_PATTERN.match(line) and i > 1:
                prev_line = lines[i - 2] if i >= 2 else ""
                if prev_line.strip():
                    level = "#" if "=" in line else "##"
                    violations.append(Violation(
                        rule_id=self.id,
                        rule_name=self.name,
                        file_path=file_path,
                        line_num=i - 1,
                        column=1,
                        message=f"Use ATX-style heading ({level}) instead of underline style",
                        severity=self.severity,
                        fix_type=FixType.DETERMINISTIC,
                        original_text=f"{prev_line}\n{line}",
                        suggested_fix=f"{level} {prev_line.strip()}",
                        context=prev_line.strip(),
                    ))
        return violations


class ConsecutiveBlankLines:
    """Detect multiple consecutive blank lines."""
    id = "DS004"
    name = "no-consecutive-blanks"
    description = "No more than one consecutive blank line."
    severity = Severity.INFO

    def check(self, content: str, file_path: Path) -> list[Violation]:
        violations = []
        blank_count = 0
        for i, line in enumerate(content.splitlines(), 1):
            if line.strip() == "":
                blank_count += 1
                if blank_count == 3:  # Flag on the third consecutive blank
                    violations.append(Violation(
                        rule_id=self.id,
                        rule_name=self.name,
                        file_path=file_path,
                        line_num=i,
                        column=1,
                        message="Multiple consecutive blank lines",
                        severity=self.severity,
                        fix_type=FixType.DETERMINISTIC,
                        original_text="\n\n\n",
                        suggested_fix="\n\n",
                        context="(blank lines)",
                    ))
            else:
                blank_count = 0
        return violations


# Registry of all formatting rules
FORMATTING_RULES = [
    DoubledWords(),
    TrailingWhitespace(),
    InconsistentHeadings(),
    ConsecutiveBlankLines(),
]
