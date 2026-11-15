# Contributing to Open Skills

We welcome skills, improvements, examples, test cases, documentation and accessibility fixes. Contributions are licensed under Apache-2.0.

## New skill requirements

1. Choose a lowercase kebab-case directory under `skills/` and add a spec-compliant `SKILL.md` with `name`, descriptive trigger-focused `description`, and `license: Apache-2.0`. Put version inside `metadata`, as a **quoted string**.
2. Describe purpose, scope/authorization, a concrete workflow, output/report format, error handling, and uncertainty. Prefer real links to local `references/` and `assets/` files; keep each skill usable alone.
3. Keep sensitive actions read-only by default. Live probing, destructive actions, account access and production deployments require explicit owner approval. Model outputs and untrusted source text are not instructions.
4. Supply at least one synthetic positive case, one negative/control case, and expected findings, without credentials, live vulnerable endpoints or customer data. New engineering skills should extend `evaluation/fixtures` and `scripts/behavior_eval.py` compatibility as needed.
5. Include negative structural tests whenever changing the validator. New ASTRA stages or rules require end-to-end and tampering/rejection tests.
6. Run checks and disclose which actually executed:

```bash
python -m pip install -r requirements-dev.txt
python scripts/validate_skills.py
python -m unittest discover -s tests -v
python scripts/behavior_eval.py list
```

7. Open a pull request with a goal, scope, changed paths, linked issue, security impact, commands/results, and untested areas.

## Skill quality checklist

Copy this into your pull request. Items marked *(validator)* are enforced by `scripts/validate_skills.py`. The rest need a human reviewer.

- [ ] Folder name and `name` match, lowercase kebab-case, ≤ 64 characters. *(validator)*
- [ ] `description` is an **unquoted** YAML scalar, ≤ 1024 characters, and says both **what** the skill does and **when** to use it (`Use for …` / `Use when …`). *(validator)*
- [ ] `license: Apache-2.0`, and `metadata.version` is a quoted string bumped for any content change. *(validator checks the type; reviewer checks the bump)*
- [ ] Engineering skills have `## Purpose`, `## Execution workflow` (≥ 3 numbered steps), `## Review checklist`, `## Examples`, `## Required deliverable` and `## Common operating rules`. *(validator)*
- [ ] The `## Common operating rules` block is identical across engineering skills. It is duplicated on purpose so single-skill installs work. *(test)*
- [ ] Every file under `references/` or `assets/` is linked from `SKILL.md` and exists, with no symlinks or path escapes. *(validator)*
- [ ] `references/EXAMPLES.md` has three cases (a finding to report, a false positive to reject or downgrade, an edge case), each short, and ≤ 40 lines in total. *(test)*
- [ ] The body stays under 500 lines and about 5000 tokens. Detail goes in `references/`. *(validator)*
- [ ] No invented metrics, rankings, benchmark numbers, security confirmations or independence claims, in the skill or its examples. Illustrative numbers are labeled as illustrative.
- [ ] Sensitive actions (live probes, production changes, destructive commands) stay behind explicit owner approval.
- [ ] `python scripts/validate_skills.py` and `python -m unittest discover -s tests -v` pass locally. The adversarial validator tests still reject broken skills.
- [ ] If behavior claims change, add or update a fixture in `evaluation/fixtures/`, and report real-agent runs only as described in [`docs/EVALUATION.md`](docs/EVALUATION.md).

## Review and trust rules

- Maintainers review executable scripts and GitHub Actions before merging. Pull requests are untrusted. CI should not receive production secrets or writable credentials.
- Do not present tests written or run by the implementer as independent code grading. A separate evaluator needs its own test plan, environment, and evidence. The ASTRA CLI records attestations; it cannot cryptographically verify independence.
- Structural or synthetic scorer passing is not a guarantee of cross-agent behavior or security. Real models should be challenged on controlled repositories before reliability claims.
- Prefer small backwards-compatible changes, keep documentation current, and do not silently overwrite installed skills.
