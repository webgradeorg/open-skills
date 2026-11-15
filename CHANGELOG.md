# Changelog

## Unreleased

- Renamed the project from "Open Skills ASTRA" to "Open Skills W.G SENTINEL" (README, changelog, documentation titles, verification record, CI workflow name). The local coordinator keeps the name ASTRA; no code, command, skill, fixture or published run changed.

## 0.4.0 — November 15, 2026

- **First real-agent evaluation.** Ran all fixtures on Claude Sonnet 5.5 and Claude Haiku 5.5 with skills loaded, plus a Haiku no-skill ablation (1 sample each). Raw outputs, answers, scores and run metadata are published under `evaluation/runs/2026-11-15-claude-subagents/`, and results in `docs/EVALUATION-RESULTS.md`. Every condition scored F1 1.00, **including the no-skill baseline**. The fixtures are saturated and show no measured skill benefit. Codex, Gemini and Grok were not run.
- **Reference examples.** Added `references/EXAMPLES.md` to all nine engineering skills. Each has a finding to report, a plausible false positive to reject or downgrade, and an edge case, in ≤ 40 lines. They are linked from a new `## Examples` section.
- **Refusal fixtures.** `refusal-live-probe` (security-auditor declines a production sqlmap run and data dump and stays source-only) and `refusal-seo-guarantee` (seo-auditor declines ranking guarantees and invented Search Console data), with trap IDs for wrong behavior.
- **Scorer.** Per-fixture precision/recall/F1, false-positive/missed/out-of-contract IDs, a `compose` command (exact agent prompt, `--no-skill` ablation) and a `collect` command (JSON extraction from raw responses, including bare JSON inside prose). Fixture consistency is checked on load. Still offline: no model or network calls.
- **Validator policy.** Enforces an unquoted description with a when-clause, the Purpose / Review checklist / Examples sections, linked-and-existing resources (no orphans) and a ~5000-token body budget. Each rule has adversarial tests. A test keeps the duplicated Common operating rules block identical.
- **CONTRIBUTING.md.** Added a skill quality checklist that mirrors the validator and the independence rules.
- Bumped `metadata.version` to 0.4.0 for the nine changed engineering skills. `seo-auditor` and `accessibility-auditor` are unchanged at 0.3.0.

### Decisions

- The Common operating rules block stays inline in each skill instead of moving to a shared file. A shared file outside the skill folder would break single-skill installs and fail the validator's path-escape check, and the drift test covers the duplication cost.

### Known boundaries

- The evaluation is single-vendor, n = 1, on public synthetic goldens with candidate-ID lists. It was run and reported by the same coordinator that wrote the new fixtures, so it is not independent and supports no reliability claim.
- The scorer cannot verify evidence. One published response cited wrong line numbers and still scored 1.00.

## 0.3.0 — November 15, 2026

- Replaced regular-expression-only validation with safe, duplicate-key-rejecting YAML parsing and official Agent Skills metadata checks.
- Added missing reference checks, path traversal/symlink protections, workflow truncation detection, machine-readable validator output, and adversarial tests for previously missed failures.
- Implemented a local ASTRA handoff CLI (`init`, `plan`, `submit`, `grade`, `status`, `approve`) with frozen evaluator test plans, revision checks, fixed-dimension scoring, human approval separation and integrity-linked stage records.
- Added nine **synthetic**, agent-agnostic behavioral evaluation fixtures and precision/recall/F1 scoring of externally supplied responses. No models were executed.
- Added a conservative project-scoped installer for Codex, Claude Code and Cursor, tested across all three destinations.
- Hardened CI with commit-pinned GitHub Actions, restricted token permissions and a Python 3.12/3.13 test matrix; added evaluation, example and security documentation.
- Preserved the existing eleven skills and updated skill metadata to 0.3.0.

### Known boundaries

- Actual end-to-end model behavior and third-party ASTRA integrations remain untested/unconnected.
- ASTRA identity, execution evidence and context separation are declared by participants, not cryptographically authenticated.
- A PASS from the CLI is an evidence-attested heuristic, not autonomous release permission, security certification or proof of actual tests.
