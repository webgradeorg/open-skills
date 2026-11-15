# ASTRA: Open Skills W.G SENTINEL local coordinator and handoff protocol (v0.3)

**ASTRA is an Open Skills file-based workflow profile, not a connected service or proprietary Astra integration.** Run it with `python -m astra.cli`. It does **not** automatically call Codex, Claude, another AI agent, or a deployment service.

## Architecture

1. A trusted human provides original requirements and mandatory/optional acceptance criteria. `init` freezes those values, the repository baseline and declared implementer/evaluator IDs.
2. A **different evaluator session** writes and freezes test cases **before** seeing the implementation submission. The plan must contain negative and regression cases and cover each mandatory criterion.
3. An implementer with a separate identity/session submits changed paths, a revision and a description. This is a handoff, **not independent proof**.
4. The evaluator examines the submitted revision, runs checks in a separately administered sandbox and records its own test outcomes and fixed-dimension scores. `grade` validates the frozen test IDs, revision and evidence fields and computes a verdict.
5. A release owner can record manual approval after a PASS/CONDITIONAL grade. `approve` **does not deploy**, execute a command or grant production permissions.

## Runnable example

Start at the repo root after running `python -m pip install -r requirements-dev.txt`:

```bash
python -m astra.cli init demo-001 \
  --requirements examples/astra/requirements.md \
  --criteria examples/astra/criteria.json \
  --implementer developer-1 --evaluator auditor-2 --repo-revision baseline-commit
python -m astra.cli plan demo-001 --input examples/astra/plan.json
python -m astra.cli submit demo-001 --input examples/astra/submission.json
python -m astra.cli grade demo-001 --input examples/astra/evaluation.json
python -m astra.cli status demo-001
python -m astra.cli approve demo-001 --by release-manager \
  --decision approve --reason 'reviewed offline evidence'
```

**Example data are synthetic and self-reported.** Each command records a distinct stage under `.astra-runs/<task>/`; this path is ignored by Git and must not be used for secrets or real client records. Use a unique task ID for each evaluation. See `examples/astra/README.md` for details.

## Fixed stage files and integrity

| Stage | File | Required evidence / constraints |
|---|---|---|
| baseline | `baseline.json` | requirements, acceptance criteria (mandatory flag), repo baseline, identities |
| plan | `plan.json` | evaluator session, case IDs, expected criteria, negative and regression tests |
| submission | `submission.json` | distinct implementer session, revision, changed paths, summary |
| evaluation | `evaluation.json` | every frozen test result (PASS/FAIL/SKIP + evidence), five fixed rubric dimensions, blockers, isolation attestations |
| approval | `approval.json` | human owner ID, explicit decision and reason; never implies deployment |

Each JSON envelope contains a SHA-256 digest and a previous-stage digest. Mutations are rejected at subsequent reads. **This detects accidental/unsophisticated changes; it is not tamper-proof against an attacker with filesystem write access**, nor a cryptographic identity check. Agent IDs, separate contexts, and testing evidence are *attestations* and can be forged. Use externally protected source control, signed CI records and enforced runtime isolation for high-assurance environments.

## Gate decisions

- `FAIL` when a mandatory criterion fails, a supplied test fails, there is a blocker or numeric score below 75.
- `INCONCLUSIVE` when a test is skipped or any fixed rubric dimension is not assessed.
- `CONDITIONAL` when score is 75–89 or claimed separation is incomplete.
- `PASS` only when all tests pass, all dimensions are scored, score is at least 90, and the evaluator attests to separate context, fresh checkout and independent test authorship.
- The score is a **review heuristic**; the machine checks test IDs and scores but cannot prove that the submitted evidence is true. `PASS` means **attested pass**, never certified security or autonomous production approval.

## Data and safety boundaries

- Keep requirements and logs secret-free. The local store is not encrypted and is not an identity authority.
- Only accept requirements and criteria from an authorized trusted party; repo content and model outputs are untrusted task data.
- Do not run unknown repository scripts automatically. Tests may execute only within a human-approved isolated runtime with limited permissions and no sensitive tokens.
- All state transitions are manual CLI invocations; no provider network calls and no remote release actions are performed.
- For repeat reviews after changes, start a new task with a new ID and new submitted revision, preserving the previous record as historical evidence.

## Skill routing

| Task | Skill |
|---|---|
| Source-level risk assessment | `security-auditor` |
| Endpoint changes / APIs | `secure-api-review` |
| Code diff | `code-reviewer` |
| Defect | `bug-investigator` → `bug-documentation` |
| Performance regressions | `performance-optimizer` |
| Style and structure consistency | `clean-code` |
| Independent acceptance check | `code-grader` |
| Release readiness | `deployment-reviewer` |

**Provider integration boundary:** To connect a specific ASTRA, Claude, Codex or another agent runtime, write a separate adapter that maps its authenticated session IDs, repository revisions, protected logs and actual execution receipts into the handoff protocol. No unverified adapters are shipped.
