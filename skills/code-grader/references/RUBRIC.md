# Fixed evaluation rubric (v1)

Lock this before examining the implementer output. Assign 0–4 to each criterion and cite evidence. Missing evidence is **not evaluated**, not an automatic passing grade.

| Dimension | Weight | 0 | 2 | 4 |
|---|---:|---|---|---|
| Functional requirements | 35% | Fails core behavior | Partial implementation | All independently checked cases pass |
| Security / authorization | 20% | Blocking exposure | Controls partially verified | Relevant controls supported by negative tests |
| Tests / regression safety | 20% | No trustworthy verification | Incomplete test coverage | Independent positive, negative and regression tests |
| Maintainability / integration | 15% | Serious architectural regression | Localized issues | Fits contracts and conventions |
| Operational readiness | 10% | Not usable / unsafe | Missing safeguards | Config, observability and rollback considered |

Score = sum(weight × criterion / 4). This is a review heuristic, NOT a universal software quality probability. Report `not evaluated` dimensions separately; do not present an overall numeric grade if critical evidence is missing.

**Hard blockers override score:** demonstrable security breach, data loss, unfulfilled mandatory acceptance requirement, or broken required deployment.

Threshold suggestions (owner may adjust only before evaluation begins):
- PASS ≥ 90 and no blockers
- CONDITIONAL 75–89 with bounded remediation
- FAIL < 75 or any blocker
- INCONCLUSIVE if requirements or evidence cannot support a decision

## Independence declaration
State: evaluator identity/context; implementer identity/context; original requirements source; whether tests were authored independently; whether checkout, execution logs and credentials were isolated; shared limitations. If the same agent authored and grades the work, label it **self-review**, not independent verification. A different prompt alone is not independence.
