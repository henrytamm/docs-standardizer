"""Rule registry and base classes."""

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Protocol


class Severity(Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class FixType(Enum):
    """Whether a fix can be applied deterministically or needs AI."""
    DETERMINISTIC = "deterministic"  # Regex/pattern-based, free
    AI_REQUIRED = "ai_required"  # Needs LLM to rewrite


@dataclass
class Violation:
    """A single style violation found in a file."""
    rule_id: str
    rule_name: str
    file_path: Path
    line_num: int
    column: int
    message: str
    severity: Severity
    fix_type: FixType
    original_text: str = ""
    suggested_fix: str = ""
    context: str = ""


@dataclass
class FileReport:
    """All violations found in a single file."""
    file_path: Path
    violations: list[Violation] = field(default_factory=list)

    @property
    def error_count(self) -> int:
        return sum(1 for v in self.violations if v.severity == Severity.ERROR)

    @property
    def warning_count(self) -> int:
        return sum(1 for v in self.violations if v.severity == Severity.WARNING)

    @property
    def deterministic_fixes(self) -> list[Violation]:
        return [v for v in self.violations if v.fix_type == FixType.DETERMINISTIC and v.suggested_fix]

    @property
    def ai_fixes(self) -> list[Violation]:
        return [v for v in self.violations if v.fix_type == FixType.AI_REQUIRED]


class Rule(Protocol):
    """Protocol for all rules to implement."""
    id: str
    name: str
    description: str
    severity: Severity

    def check(self, content: str, file_path: Path) -> list[Violation]:
        """Check content and return violations."""
        ...
