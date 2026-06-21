# docs-standardizer

A documentation standardization tool that **finds and fixes** style, formatting, and metadata issues across large doc sets. Deterministic rules run free; AI-powered rewrites are optional.

Born from standardizing 500+ documentation files in a single sweep — this tool packages that process for anyone to run.

## How it works

```
docs-standardizer docs/          # Lint only — free, no API key
docs-standardizer docs/ --fix    # Auto-fix deterministic issues (doubled words, whitespace, terms)
docs-standardizer docs/ --fix --ai   # Fix everything — including AI-powered voice/style rewrites
```

**Two modes, by design:**

| Mode | What it does | Cost |
|------|-------------|------|
| Lint (`default`) | Scans files and reports violations | Free |
| Fix (`--fix`) | Applies regex-based corrections (doubled words, trailing whitespace, terms) | Free |
| AI Fix (`--fix --ai`) | Rewrites passive voice, modals, permissive language using an LLM | Requires API key |

The AI is optional and costs money. The tool is useful without it.

## Quick start

```bash
# Install
git clone https://github.com/henrytamm/docs-standardizer.git
cd docs-standardizer
pip install -e .

# Scan your docs
docs-standardizer path/to/docs/

# Fix what can be fixed for free
docs-standardizer path/to/docs/ --fix

# Preview what AI would change (no modifications)
docs-standardizer path/to/docs/ --dry-run --ai

# Fix everything (requires API key)
docs-standardizer path/to/docs/ --fix --ai
```

## Setting up AI (optional)

```bash
# Option 1: Environment variable
export ANTHROPIC_API_KEY=sk-ant-...

# Option 2: Interactive setup (saves to ~/.docs-standardizer/config.yml)
docs-standardizer --setup
```

Get an API key at [console.anthropic.com](https://console.anthropic.com).

## Rules

| ID | Rule | Severity | Fix Type | What it catches |
|----|------|----------|----------|----------------|
| DS001 | `no-doubled-words` | error | Auto | "the the", "is is" |
| DS002 | `no-trailing-whitespace` | warning | Auto | Trailing spaces/tabs |
| DS003 | `consistent-headings` | warning | Auto | Mixed ATX/Setext headings |
| DS004 | `no-consecutive-blanks` | info | Auto | 3+ blank lines in a row |
| DS010 | `no-passive-voice` | warning | AI | "is created", "was generated" |
| DS011 | `no-modal-verbs` | warning | AI | might, should, would, could |
| DS012 | `no-permissive-language` | warning | AI | "lets you", "allows you to" |
| DS013 | `no-future-tense` | warning | Auto | "will restart", "shall return" |
| DS014 | `no-weasel-words` | info | Auto | simply, basically, obviously |
| DS020 | `no-broken-links` | error | AI | Internal links to missing files |
| DS021 | `no-placeholder-text` | error | AI | TODO, FIXME, TBD, Lorem ipsum |
| DS022 | `require-alt-text` | warning | AI | Images without alt text |
| DS023 | `consistent-terminology` | info | Auto | "email" vs "e-mail" in same doc |

## Example output

```
examples/sample-docs/getting-started.md

  3:34   x error    DS001  Doubled word: 'the the' (auto-fix)
  7:1    ! warning  DS011  Modal verb 'should' — use 'can' or rewrite directly (ai-fix)
  7:40   ! warning  DS011  Modal verb 'might' — use 'can' or rewrite directly (ai-fix)
  13:42  i info     DS014  Weasel word: 'basically' — remove or be specific (auto-fix)
  15:1   ! warning  DS012  Permissive language: 'lets you' — use imperative voice (ai-fix)
  15:52  i info     DS014  Weasel word: 'Simply' — remove or be specific (auto-fix)
  19:1   ! warning  DS010  Passive voice: 'is started' (ai-fix)
  21:1   ! warning  DS022  Image missing alt text (ai-fix)
  23:1   x error    DS021  Placeholder text: 'TODO' (ai-fix)
  25:1   i info     DS023  Inconsistent term: 'e-mail' — use 'email' consistently (auto-fix)

==================================================
10 problems (2 errors, 5 warnings, 3 info) in 1 file
Run with --fix to auto-apply 5 deterministic fixes
Run with --fix --ai to apply 5 AI-powered fixes (requires API key)
```

## Configuration

Create `.docs-standardizer.yml` in your project root:

```yaml
file_types:
  - "*.md"
  - "*.xml"
  - "*.rst"

exclude:
  - "node_modules/**"
  - "vendor/**"

rules:
  formatting:
    enabled: true
  voice:
    enabled: true
  metadata:
    enabled: true

ai:
  model: "claude-sonnet-4-20250514"
  confirm_before_fix: true
  max_files_per_run: 50
```

## CI integration

```yaml
# GitHub Actions
- name: Check documentation standards
  run: |
    pip install docs-standardizer
    docs-standardizer docs/ --severity error
```

The tool exits with code 1 if any errors are found — gate PRs on doc quality.

## Design philosophy

1. **Free by default.** The tool catches real issues without AI. AI is an accelerant, not a requirement.
2. **Fix, don't just flag.** Linters that only report problems create work. This tool resolves what it can.
3. **Cost-conscious AI.** Deterministic checks run first. AI is only called for judgment calls that regex can't handle.
4. **Scale-ready.** Built to run across hundreds of files in a single pass — not just one doc at a time.

## Compared to other tools

| | docs-standardizer | Vale | docs-linter |
|---|---|---|---|
| Focus | Find AND fix | Find only | Find only |
| AI fixes | Yes (optional) | No | No |
| Deterministic fixes | Yes | No (reports only) | No (reports only) |
| Cost to lint | Free | Free | Free |
| Bulk operations | Designed for 100s of files | Per-file | Per-file |

## Development

```bash
# Install with dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run on the included examples
docs-standardizer examples/sample-docs/
```

## License

MIT
