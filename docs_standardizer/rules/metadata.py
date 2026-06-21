"""Metadata and link rules — deterministic checks."""

import re
from pathlib import Path

from . import FixType, Severity, Violation


class BrokenInternalLinks:
    """Detect internal links pointing to non-existent files."""
    id = "DS020"
    name = "no-broken-links"
    description = "Internal links must point to existing files."
    severity = Severity.ERROR

    # Markdown links: [text](path)
    MD_LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
    # XML href: href="path"
    XML_HREF = re.compile(r'href="([^"]+)"')

    def check(self, content: str, file_path: Path) -> list[Violation]:
        violations = []
        base_dir = file_path.parent

        for i, line in enumerate(content.splitlines(), 1):
            # Check Markdown links
            for match in self.MD_LINK.finditer(line):
                link_path = match.group(2)
                if self._is_internal_link(link_path):
                    resolved = base_dir / link_path.split("#")[0]
                    if not resolved.exists():
                        violations.append(Violation(
                            rule_id=self.id,
                            rule_name=self.name,
                            file_path=file_path,
                            line_num=i,
                            column=match.start() + 1,
                            message=f"Broken link: '{link_path}' — file not found",
                            severity=self.severity,
                            fix_type=FixType.AI_REQUIRED,
                            original_text=match.group(0),
                            context=line.strip(),
                        ))

            # Check XML hrefs
            for match in self.XML_HREF.finditer(line):
                link_path = match.group(1)
                if self._is_internal_link(link_path):
                    resolved = base_dir / link_path.split("#")[0]
                    if not resolved.exists():
                        violations.append(Violation(
                            rule_id=self.id,
                            rule_name=self.name,
                            file_path=file_path,
                            line_num=i,
                            column=match.start() + 1,
                            message=f"Broken link: '{link_path}' — file not found",
                            severity=self.severity,
                            fix_type=FixType.AI_REQUIRED,
                            original_text=match.group(0),
                            context=line.strip(),
                        ))

        return violations

    @staticmethod
    def _is_internal_link(path: str) -> bool:
        """Return True if the link is internal (not a URL or anchor)."""
        if path.startswith(("http://", "https://", "mailto:", "#")):
            return False
        if not path or path.startswith("{"):  # Template variables
            return False
        return True


class PlaceholderText:
    """Detect leftover placeholder or TODO text."""
    id = "DS021"
    name = "no-placeholder-text"
    description = "Remove TODO, FIXME, TBD, and Lorem ipsum from published docs."
    severity = Severity.ERROR

    PATTERNS = [
        re.compile(r"\bTODO\b"),
        re.compile(r"\bFIXME\b"),
        re.compile(r"\bTBD\b"),
        re.compile(r"\bXXX\b"),
        re.compile(r"\bLorem\s+ipsum\b", re.IGNORECASE),
        re.compile(r"\b(PLACEHOLDER|REPLACE_ME|INSERT_HERE)\b"),
    ]

    def check(self, content: str, file_path: Path) -> list[Violation]:
        violations = []
        for i, line in enumerate(content.splitlines(), 1):
            for pattern in self.PATTERNS:
                for match in pattern.finditer(line):
                    violations.append(Violation(
                        rule_id=self.id,
                        rule_name=self.name,
                        file_path=file_path,
                        line_num=i,
                        column=match.start() + 1,
                        message=f"Placeholder text: '{match.group(0)}'",
                        severity=self.severity,
                        fix_type=FixType.AI_REQUIRED,
                        original_text=match.group(0),
                        context=line.strip(),
                    ))
        return violations


class MissingAltText:
    """Detect images without alt text."""
    id = "DS022"
    name = "require-alt-text"
    description = "Images must have descriptive alt text for accessibility."
    severity = Severity.WARNING

    # Markdown images with empty alt: ![](path)
    EMPTY_ALT = re.compile(r"!\[\s*\]\([^)]+\)")

    def check(self, content: str, file_path: Path) -> list[Violation]:
        if file_path.suffix not in (".md", ".markdown"):
            return []

        violations = []
        for i, line in enumerate(content.splitlines(), 1):
            for match in self.EMPTY_ALT.finditer(line):
                violations.append(Violation(
                    rule_id=self.id,
                    rule_name=self.name,
                    file_path=file_path,
                    line_num=i,
                    column=match.start() + 1,
                    message="Image missing alt text",
                    severity=self.severity,
                    fix_type=FixType.AI_REQUIRED,
                    original_text=match.group(0),
                    context=line.strip(),
                ))
        return violations


class InconsistentTerminology:
    """Detect inconsistent terminology within a document."""
    id = "DS023"
    name = "consistent-terminology"
    description = "Use consistent terms throughout a document."
    severity = Severity.INFO

    # Common inconsistencies: (preferred, alternatives)
    TERM_GROUPS = [
        ("email", ["e-mail"]),
        ("website", ["web site", "web-site"]),
        ("setup", ["set up"]),  # As a noun
        ("login", ["log in"]),  # As a noun
        ("filename", ["file name", "file-name"]),
        ("dropdown", ["drop-down", "drop down"]),
        ("checkbox", ["check box", "check-box"]),
    ]

    def check(self, content: str, file_path: Path) -> list[Violation]:
        violations = []
        content_lower = content.lower()

        for preferred, alternatives in self.TERM_GROUPS:
            # Only flag if the preferred term is NOT used but an alternative IS
            has_preferred = preferred in content_lower
            for alt in alternatives:
                if alt in content_lower and has_preferred:
                    # Both forms exist — flag the alternative
                    for i, line in enumerate(content.splitlines(), 1):
                        alt_pattern = re.compile(re.escape(alt), re.IGNORECASE)
                        for match in alt_pattern.finditer(line):
                            violations.append(Violation(
                                rule_id=self.id,
                                rule_name=self.name,
                                file_path=file_path,
                                line_num=i,
                                column=match.start() + 1,
                                message=f"Inconsistent term: '{match.group(0)}' — use '{preferred}' consistently",
                                severity=self.severity,
                                fix_type=FixType.DETERMINISTIC,
                                original_text=match.group(0),
                                suggested_fix=preferred,
                                context=line.strip(),
                            ))
        return violations


# Registry of all metadata rules
METADATA_RULES = [
    BrokenInternalLinks(),
    PlaceholderText(),
    MissingAltText(),
    InconsistentTerminology(),
]
