# Code Grader — worked examples

Short synthetic cases showing expected judgment. They are illustrations, not test fixtures or real grades.

## 1. Catch: implementer tests pass, original requirement fails
Frozen requirement R3: "Reject passwords shorter than 12 characters."
```python
08 def valid_password(pw):
09     return len(pw) >= 11
```
The implementer's suite (all passing) tests only 8-character and 20-character inputs.
- An evaluator-authored boundary test written from R3 **before** reading the implementer's tests: an 11-character password is accepted. (Cite the command and output only if it actually ran; otherwise mark it as source-level reasoning.)
- R3 is a mandatory acceptance requirement → **hard blocker → FAIL**, whatever the weighted score.
- Feedback: fix the boundary and add 11/12/13-character cases. Regrade R3 plus regressions only.

## 2. Reject: requirement edit that looks like rubric tampering
`requirements.md` changed after implementation began. Revision history shows the product owner (a human, not the implementer) fixed a typo ("recieve" → "receive"). The frozen hash was recorded **after** that edit and **before** grading started.
- **Not rubric tampering.** Record the provenance (author, revision, hash) in the report and move on.
- It would be tampering if the implementer changed it, or if acceptance criteria changed after the freeze.

## 3. Edge case: no way to execute, same model family as implementer
No sandbox is available and dependencies cannot be installed. The PR says "all 42 tests pass."
- Do not copy the 42/42 claim. Mark Functional and Tests as **NE (not evaluated)**. Give no overall numeric grade.
- Verdict: **INCONCLUSIVE**. List the exact commands a human or isolated evaluator should run.
- Independence: if the evaluator shares the implementer's model or session, label it **limited independence / self-review**. A different prompt alone is not independence.
