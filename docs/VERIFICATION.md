# Open Skills W.G SENTINEL v0.4: Local verification record

**Date:** 2026-11-15  
**Environment:** Python 3.13.18, PyYAML 6.0.3, Linux container  
**Basis:** v0.3 source archive supplied by the repository owner, plus the v0.4 changes listed in `CHANGELOG.md`

| Check performed | Result |
|---|---|
| `python scripts/validate_skills.py --json` | PASS — all 11 skills; 0 structural/policy issues |
| `python scripts/validate_skills.py --spec-only` | PASS — 11 skills |
| `python -m unittest discover -s tests -v` | PASS — 68 tests |
| `python -m compileall -q astra scripts tests` | PASS |
| `python scripts/install_skills.py --agent codex --project . --skill security-auditor` | PASS — dry-run destination confirmed; no files written |
| `python scripts/behavior_eval.py list` | PASS — 11 synthetic cases listed (9 detection, 2 refusal) |
| Full ASTRA CLI sample: init → plan → submit → grade → status → approve, in a temporary runs directory | PASS — stages written and verified. The synthetic grade is **not** an actual code grade, and `release_authorized` stayed `false` |
| Real-agent run on the 11 fixtures (see [EVALUATION-RESULTS.md](EVALUATION-RESULTS.md)) | Executed: Claude Sonnet 5.5 + skill, Claude Haiku 5.5 + skill, Claude Haiku 5.5 without skill; 1 sample each; all three scored F1 1.00 on synthetic ID matching |
| Published run raw → answers re-derivation | PASS — `test_published_runs_rederive_from_raw_outputs` |
| CI workflow configuration | Python 3.12/3.13 matrix, pinned actions, read-only token scope; **not run on GitHub Actions** |

### New checks added in v0.4 (each has an adversarial test)

- Quoted `description`, a missing "Use for/when …" clause, and descriptions over 1024 characters are rejected.
- Missing `## Purpose`, `## Review checklist` or `## Examples` sections, an Examples section with no `references/` link, and a missing `references/EXAMPLES.md` are rejected.
- Files under `references/` or `assets/` that `SKILL.md` does not link are rejected.
- Bodies over the ~5000-token budget are rejected.
- The shared `## Common operating rules` block must be identical across the nine engineering skills. Examples must be ≤ 40 lines with three cases.
- Fixtures whose expected IDs are not candidates, or whose `case_id` does not match the directory, are rejected.

### Not tested or claimed

- No Codex, Gemini, Grok or other non-Anthropic agent was run. The real-agent run is single-vendor, single-sample, on public synthetic goldens. The coordinator that wrote the refusal fixtures also ran and reported the evaluation, so it is **not independent**.
- The no-skill baseline matched the skill-loaded runs, so **no benefit from the skills was measured**.
- Subagents ran inside an agent harness with file tools and account context. They were not sandboxed.
- No security scanner, production API, database, server or deployment was accessed or tested.
- No isolated real-world grading environment was provisioned, no identities were cryptographically authenticated, and no test evidence was independently signed.
- GitHub Actions execution remains to be confirmed after push.

### Interpretation

The repository instructions, validation scripts, test harness, installer destinations and local ASTRA state machine passed the checks above. Two Claude models produced the expected finding IDs on eleven small synthetic scenarios, with and without the skills. This is **not** proof that AI agents reliably detect defects, refuse unsafe requests in real sessions, or that a production system is safe.
