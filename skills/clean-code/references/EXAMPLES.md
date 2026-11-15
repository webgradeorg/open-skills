# Clean Code — worked examples

Short synthetic cases showing expected judgment. They are illustrations, not test fixtures or real refactors.

## 1. Normalize: logging drift in one module
Three modules use `logger = logging.getLogger(__name__)`, and CONTRIBUTING says "use logging, not print." `export.py` uses `print()` and a private `_log()` helper.
- Finding: logging drift (`export.py:5`, `:31`, `:58`).
- Before changing anything, search tests for stdout assertions (`capsys`, `capfd`, snapshot files). If some exist, update them in the same commit or record an exception.
- Change: use the module logger with the same messages and levels. Delete `_log()` only if nothing else imports it.

## 2. Reject: style rule that the repo does not use
A reviewer flags 100–120 character lines as a PEP 8 violation. `pyproject.toml` sets `[tool.ruff] line-length = 120`, and CI runs `ruff check`.
- **Not a finding.** The repository config is the source of truth, not an external default.
- Do not reflow files to 79 columns. That churns the diff and hides real changes.

## 3. Edge case: conflicting conventions
`CONTRIBUTING.md` says YAML uses 2-space indentation. `.editorconfig` sets `indent_size = 4` for `*.yml`. Existing files are split about 50/50.
- Do **not** pick a winner and run a sweep. Record the conflict in the style contract under "Exceptions and rationale."
- Ask the maintainer to decide, then propose one config change plus a separate formatting-only commit.
