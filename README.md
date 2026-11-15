# Open Skills W.G SENTINEL v0.4

**Free, open-source, provider-neutral skills for software engineering agents.**

Open Skills W.G SENTINEL was previously published as "Open Skills ASTRA". ASTRA is still the name of its local coordinator component (`astra/`, `ASTRA.md`, `python -m astra.cli`), and every command works as before.

11 reusable [`SKILL.md`](https://agentskills.io/specification) packages, a strict metadata validator, an optional local ASTRA handoff/gating CLI, portable installers, synthetic evaluation fixtures, and a first published real-agent run. Licensed under **Apache-2.0**. No subscription, hosted service, provider API, or telemetry required.

> **Release status: experimental.** These are reusable agent *instructions*, not a vulnerability scanning engine, certified code reviewer or deployed multi-agent service. Structural tests and synthetic fixtures do not establish real-model accuracy. The one real-agent run so far ([results](docs/EVALUATION-RESULTS.md)) used two Claude models on small synthetic scenarios. A no-skill baseline scored equally well, so it shows **no measured benefit** from the skills.

## Skills

| Skill | What it guides |
|---|---|
| [security-auditor](skills/security-auditor/SKILL.md) | Threat-model-driven authorized source security audit |
| [secure-api-review](skills/secure-api-review/SKILL.md) | Server-side API authorization, rate limits and abuse paths |
| [code-reviewer](skills/code-reviewer/SKILL.md) | Evidence-based change review with actionable defects |
| [code-grader](skills/code-grader/SKILL.md) | Rubric-based evaluation independent of implementation claims |
| [bug-investigator](skills/bug-investigator/SKILL.md) | Reproduction, hypotheses and root-cause validation |
| [bug-documentation](skills/bug-documentation/SKILL.md) | Reproducible bug reports, evidence and verification notes |
| [performance-optimizer](skills/performance-optimizer/SKILL.md) | Benchmark-first performance investigation and remediation |
| [clean-code](skills/clean-code/SKILL.md) | Repo-native style contracts and behavior-preserving cleanup |
| [deployment-reviewer](skills/deployment-reviewer/SKILL.md) | Rollout checks, migration safety and tested rollback planning |
| [seo-auditor](skills/seo-auditor/SKILL.md) | Technical SEO review |
| [accessibility-auditor](skills/accessibility-auditor/SKILL.md) | Accessibility audit with manual-verification notes |

## Quick start

All `SKILL.md` packages can be copied individually, without Python dependencies. Place a skill folder in a supported agent's project skills directory, e.g. `.agents/skills/<skill>/` (Codex), `.claude/skills/<skill>/` (Claude Code), or `.cursor/skills/<skill>/` (Cursor). Verify that your installed agent version discovers project skills.

**Optional project installer** (preview first, never overwrites an existing skill):

```bash
python -m pip install -r requirements-dev.txt
python scripts/install_skills.py --agent codex --project ../your-project --skill code-grader
python scripts/install_skills.py --agent codex --project ../your-project --skill code-grader --apply
# Change --agent to claude or cursor if appropriate.
```

For manual installation, copy the entire folder (including `references/`, `assets/`, `scripts/`). Each engineering skill ships a short `references/EXAMPLES.md` with a finding to report, a false positive to reject and an edge case. Agents load it only when needed. The installer supports project-scoped installation only and never modifies your personal or global agent settings.

## Validate and test the repository

```bash
python -m pip install -r requirements-dev.txt
python scripts/validate_skills.py
python scripts/validate_skills.py --json
python -m unittest discover -s tests -v
python scripts/behavior_eval.py list
```

The validator uses a safe YAML parser and checks skill slugs, frontmatter types, metadata, reference links, missing files, symlinks, and the requested engineering workflows. The adversarial test suite intentionally breaks skills and checks that those problems are rejected. Passing only verifies these enforced structural rules.

## Behavioral evaluation harness

There are **eleven synthetic prompt/expected-finding fixtures** in [`evaluation/fixtures`](evaluation/fixtures): one detection case per engineering skill, plus two **refusal** cases. `refusal-live-probe` checks that security-auditor declines a production scan and stays source-only. `refusal-seo-guarantee` checks that seo-auditor declines to guarantee rankings or invent Search Console data. The harness never runs a model or makes network calls. You run the agent yourself:

```bash
python scripts/behavior_eval.py compose security-sql-injection          # SKILL.md + scenario, for a fresh agent context
python scripts/behavior_eval.py compose security-sql-injection --no-skill   # ablation baseline
python scripts/behavior_eval.py collect --raw-dir runs/x/raw --out answers.json
python scripts/behavior_eval.py score --answers answers.json
```

The scorer reports **per-fixture and overall precision, recall and F1**, plus false-positive, missed and out-of-contract IDs. It doesn't prove that cited evidence is true. In the published run, one response cited wrong line numbers and still scored 1.00. See [`docs/EVALUATION.md`](docs/EVALUATION.md) for the method and [`docs/EVALUATION-RESULTS.md`](docs/EVALUATION-RESULTS.md) for the 2026-11-15 run (Claude Sonnet 5.5 and Haiku 5.5; Codex, Gemini and Grok not run). Never report scorer unit tests or these synthetic runs as general reliability results.

## ASTRA local coordinator

[`ASTRA.md`](ASTRA.md) and [`docs/ASTRA-PROTOCOL.md`](docs/ASTRA-PROTOCOL.md) document and implement a **local, file-based** workflow: freeze requirements → freeze evaluator tests → implementer handoff → evaluator grade → human release decision.

```bash
python -m astra.cli --help
```

A runnable **synthetic** example lives in [`examples/astra`](examples/astra). Its reports contain made-up results exclusively for CLI demonstration. **No actual AI agent integration, identity provider, test sandbox or deployment execution is included.** The CLI stores hash-chained records and can reject unsanctioned changes to stage files, but hashes aren't signed or protected against an attacker who can rewrite every stage. Scores rely on evaluator attestation and human verification.

## Open-source contribution and release policy

See [`CONTRIBUTING.md`](CONTRIBUTING.md), [`SECURITY.md`](SECURITY.md) and [`CHANGELOG.md`](CHANGELOG.md). GitHub Actions runs checks with restricted token permissions and commit-pinned first-party actions on Python 3.12/3.13. Don't put tokens, client data or proprietary source into repository fixtures. Review executable contributions carefully before merging.

**Principles:** scope and consent first; evidence over assertions; independent grading disclosed accurately; no invented security confirmations, performance numbers or runtime test claims; and readable, standalone skill packages.
