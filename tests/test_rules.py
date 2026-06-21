"""Tests for documentation rules."""

from pathlib import Path

from docs_standardizer.rules import FixType, Severity
from docs_standardizer.rules.formatting import (
    ConsecutiveBlankLines,
    DoubledWords,
    InconsistentHeadings,
    TrailingWhitespace,
)
from docs_standardizer.rules.metadata import (
    InconsistentTerminology,
    MissingAltText,
    PlaceholderText,
)
from docs_standardizer.rules.voice import (
    FutureTense,
    ModalVerbs,
    PassiveVoice,
    PermissiveLanguage,
    WeaselWords,
)

FAKE_MD = Path("test.md")
FAKE_XML = Path("test.xml")


class TestDoubledWords:
    def test_catches_doubled_words(self):
        rule = DoubledWords()
        violations = rule.check("The the server restarts.", FAKE_MD)
        assert len(violations) == 1
        assert violations[0].suggested_fix == "The"

    def test_ignores_different_words(self):
        rule = DoubledWords()
        violations = rule.check("The server the application uses.", FAKE_MD)
        assert len(violations) == 0


class TestTrailingWhitespace:
    def test_catches_trailing_spaces(self):
        rule = TrailingWhitespace()
        violations = rule.check("Hello world   \nGoodbye", FAKE_MD)
        assert len(violations) == 1
        assert violations[0].line_num == 1

    def test_clean_lines_pass(self):
        rule = TrailingWhitespace()
        violations = rule.check("No trailing spaces here\nOr here", FAKE_MD)
        assert len(violations) == 0


class TestInconsistentHeadings:
    def test_catches_setext_heading(self):
        rule = InconsistentHeadings()
        content = "My Heading\n=========="
        violations = rule.check(content, FAKE_MD)
        assert len(violations) == 1
        assert "ATX-style" in violations[0].message

    def test_ignores_atx_headings(self):
        rule = InconsistentHeadings()
        content = "# My Heading\n## Another"
        violations = rule.check(content, FAKE_MD)
        assert len(violations) == 0

    def test_skips_non_markdown(self):
        rule = InconsistentHeadings()
        content = "My Heading\n=========="
        violations = rule.check(content, FAKE_XML)
        assert len(violations) == 0


class TestConsecutiveBlankLines:
    def test_catches_triple_blank(self):
        rule = ConsecutiveBlankLines()
        content = "Line 1\n\n\n\nLine 2"
        violations = rule.check(content, FAKE_MD)
        assert len(violations) == 1

    def test_allows_double_blank(self):
        rule = ConsecutiveBlankLines()
        content = "Line 1\n\nLine 2"
        violations = rule.check(content, FAKE_MD)
        assert len(violations) == 0


class TestPassiveVoice:
    def test_catches_passive(self):
        rule = PassiveVoice()
        violations = rule.check("The file is deleted by the system.", FAKE_MD)
        assert len(violations) == 1
        assert violations[0].fix_type == FixType.AI_REQUIRED

    def test_allows_exceptions(self):
        rule = PassiveVoice()
        violations = rule.check("Python 3.9 is required.", FAKE_MD)
        assert len(violations) == 0


class TestModalVerbs:
    def test_catches_should(self):
        rule = ModalVerbs()
        violations = rule.check("You should restart the server.", FAKE_MD)
        assert len(violations) == 1
        assert "should" in violations[0].message

    def test_catches_might(self):
        rule = ModalVerbs()
        violations = rule.check("This might cause issues.", FAKE_MD)
        assert len(violations) == 1


class TestPermissiveLanguage:
    def test_catches_lets_you(self):
        rule = PermissiveLanguage()
        violations = rule.check("This feature lets you create dashboards.", FAKE_MD)
        assert len(violations) == 1

    def test_catches_allows_you_to(self):
        rule = PermissiveLanguage()
        violations = rule.check("The API allows you to query data.", FAKE_MD)
        assert len(violations) == 1


class TestFutureTense:
    def test_catches_will(self):
        rule = FutureTense()
        violations = rule.check("The system will restart.", FAKE_MD)
        assert len(violations) == 1

    def test_allows_present(self):
        rule = FutureTense()
        violations = rule.check("The system restarts.", FAKE_MD)
        assert len(violations) == 0


class TestWeaselWords:
    def test_catches_simply(self):
        rule = WeaselWords()
        violations = rule.check("Simply click the button.", FAKE_MD)
        assert len(violations) == 1

    def test_catches_basically(self):
        rule = WeaselWords()
        violations = rule.check("It basically works the same way.", FAKE_MD)
        assert len(violations) == 1


class TestPlaceholderText:
    def test_catches_todo(self):
        rule = PlaceholderText()
        violations = rule.check("TODO: add more details here", FAKE_MD)
        assert len(violations) == 1
        assert violations[0].severity == Severity.ERROR

    def test_catches_lorem(self):
        rule = PlaceholderText()
        violations = rule.check("Lorem ipsum dolor sit amet", FAKE_MD)
        assert len(violations) == 1


class TestMissingAltText:
    def test_catches_empty_alt(self):
        rule = MissingAltText()
        violations = rule.check("![](image.png)", FAKE_MD)
        assert len(violations) == 1

    def test_allows_alt_text(self):
        rule = MissingAltText()
        violations = rule.check("![A diagram](image.png)", FAKE_MD)
        assert len(violations) == 0


class TestInconsistentTerminology:
    def test_catches_mixed_terms(self):
        rule = InconsistentTerminology()
        content = "Send an email to the user.\nThe e-mail arrives instantly."
        violations = rule.check(content, FAKE_MD)
        assert len(violations) == 1
        assert violations[0].suggested_fix == "email"
