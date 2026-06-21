"""Voice and tone rules — mix of deterministic and AI-required."""

import re
from pathlib import Path

from . import FixType, Severity, Violation


class PassiveVoice:
    """Detect passive voice constructions."""
    id = "DS010"
    name = "no-passive-voice"
    description = "Prefer active voice in technical documentation."
    severity = Severity.WARNING

    # Common passive constructions
    PASSIVE_PATTERNS = [
        re.compile(r"\b(is|are|was|were|be|been|being)\s+(being\s+)?\w+ed\b", re.IGNORECASE),
    ]

    # False positive exclusions (past participles used as adjectives)
    EXCEPTIONS = {"is required", "are required", "is expected", "is recommended",
                  "is configured", "is enabled", "is disabled", "is installed",
                  "is located", "is based", "are based", "is named"}

    def check(self, content: str, file_path: Path) -> list[Violation]:
        violations = []
        for i, line in enumerate(content.splitlines(), 1):
            if _is_code_context(line, file_path):
                continue
            for pattern in self.PASSIVE_PATTERNS:
                for match in pattern.finditer(line):
                    matched_text = match.group(0).lower()
                    if matched_text not in self.EXCEPTIONS:
                        violations.append(Violation(
                            rule_id=self.id,
                            rule_name=self.name,
                            file_path=file_path,
                            line_num=i,
                            column=match.start() + 1,
                            message=f"Passive voice: '{match.group(0)}'",
                            severity=self.severity,
                            fix_type=FixType.AI_REQUIRED,
                            original_text=line.strip(),
                            context=line.strip(),
                        ))
        return violations


class ModalVerbs:
    """Detect weak modal verbs (might, should, would, could)."""
    id = "DS011"
    name = "no-modal-verbs"
    description = "Replace modal verbs with 'can' or direct statements."
    severity = Severity.WARNING

    MODALS = re.compile(
        r"\b(might|should|would|could|shall|may)\b", re.IGNORECASE
    )

    def check(self, content: str, file_path: Path) -> list[Violation]:
        violations = []
        for i, line in enumerate(content.splitlines(), 1):
            if _is_code_context(line, file_path):
                continue
            for match in self.MODALS.finditer(line):
                violations.append(Violation(
                    rule_id=self.id,
                    rule_name=self.name,
                    file_path=file_path,
                    line_num=i,
                    column=match.start() + 1,
                    message=f"Modal verb '{match.group(0)}' — use 'can' or rewrite directly",
                    severity=self.severity,
                    fix_type=FixType.AI_REQUIRED,
                    original_text=line.strip(),
                    context=line.strip(),
                ))
        return violations


class PermissiveLanguage:
    """Detect permissive language patterns."""
    id = "DS012"
    name = "no-permissive-language"
    description = "Avoid 'lets you', 'allows you to', 'enables you to'."
    severity = Severity.WARNING

    PATTERNS = [
        re.compile(r"\b(lets?\s+you)\b", re.IGNORECASE),
        re.compile(r"\b(allows?\s+you\s+to)\b", re.IGNORECASE),
        re.compile(r"\b(enables?\s+you\s+to)\b", re.IGNORECASE),
        re.compile(r"\b(gives?\s+you\s+the\s+ability)\b", re.IGNORECASE),
    ]

    def check(self, content: str, file_path: Path) -> list[Violation]:
        violations = []
        for i, line in enumerate(content.splitlines(), 1):
            if _is_code_context(line, file_path):
                continue
            for pattern in self.PATTERNS:
                for match in pattern.finditer(line):
                    violations.append(Violation(
                        rule_id=self.id,
                        rule_name=self.name,
                        file_path=file_path,
                        line_num=i,
                        column=match.start() + 1,
                        message=f"Permissive language: '{match.group(0)}' — use imperative voice",
                        severity=self.severity,
                        fix_type=FixType.AI_REQUIRED,
                        original_text=line.strip(),
                        context=line.strip(),
                    ))
        return violations


class FutureTense:
    """Detect future tense usage."""
    id = "DS013"
    name = "no-future-tense"
    description = "Use present tense in documentation."
    severity = Severity.WARNING

    PATTERN = re.compile(r"\b(will|shall)\s+\w+", re.IGNORECASE)

    def check(self, content: str, file_path: Path) -> list[Violation]:
        violations = []
        for i, line in enumerate(content.splitlines(), 1):
            if _is_code_context(line, file_path):
                continue
            for match in self.PATTERN.finditer(line):
                violations.append(Violation(
                    rule_id=self.id,
                    rule_name=self.name,
                    file_path=file_path,
                    line_num=i,
                    column=match.start() + 1,
                    message=f"Future tense: '{match.group(0)}' — use present tense",
                    severity=self.severity,
                    fix_type=FixType.DETERMINISTIC,
                    original_text=match.group(0),
                    context=line.strip(),
                ))
        return violations


class WeaselWords:
    """Detect vague or hedging language."""
    id = "DS014"
    name = "no-weasel-words"
    description = "Avoid vague qualifiers: simply, basically, obviously, just, very."
    severity = Severity.INFO

    WORDS = re.compile(
        r"\b(simply|basically|obviously|clearly|just|very|really|quite|rather|somewhat)\b",
        re.IGNORECASE,
    )

    def check(self, content: str, file_path: Path) -> list[Violation]:
        violations = []
        for i, line in enumerate(content.splitlines(), 1):
            if _is_code_context(line, file_path):
                continue
            for match in self.WORDS.finditer(line):
                violations.append(Violation(
                    rule_id=self.id,
                    rule_name=self.name,
                    file_path=file_path,
                    line_num=i,
                    column=match.start() + 1,
                    message=f"Weasel word: '{match.group(0)}' — remove or be specific",
                    severity=self.severity,
                    fix_type=FixType.DETERMINISTIC,
                    original_text=match.group(0),
                    context=line.strip(),
                ))
        return violations


def _is_code_context(line: str, file_path: Path) -> bool:
    """Skip lines that are likely code (fenced blocks, inline code, etc.)."""
    stripped = line.strip()
    if stripped.startswith("```"):
        return True
    if stripped.startswith("`") and stripped.endswith("`"):
        return True
    if stripped.startswith("    ") and file_path.suffix in (".md", ".markdown"):
        return True
    # XML code elements
    if "<codeph>" in stripped or "<codeblock>" in stripped:
        return True
    return False


# Registry of all voice rules
VOICE_RULES = [
    PassiveVoice(),
    ModalVerbs(),
    PermissiveLanguage(),
    FutureTense(),
    WeaselWords(),
]
