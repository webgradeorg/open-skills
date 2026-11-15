# Deployment Reviewer — worked examples

Short synthetic cases showing expected judgment. They are illustrations, not test fixtures or real releases.

## 1. Block: NOT NULL column during a rolling deploy
```sql
01 ALTER TABLE users ADD COLUMN plan text NOT NULL;
```
This is a rolling deploy. Old pods keep serving for about 15 minutes, and they insert users without `plan`.
- Blocker: version skew. Old-version inserts fail once the migration runs. If the table has rows, the migration itself may also fail.
- Verdict: **NO-GO** as written.
- Condition to proceed: expand/contract. Add the column as nullable (or with a default), deploy code that writes it, backfill, then add the constraint in a later release.

## 2. Reject: "no rollback plan" on an immutable static deploy
A static documentation site. Every release is an immutable artifact, and rollback is "promote previous artifact." The release log shows this was exercised on a staging rollback last week (run link supplied).
- **Not a blocker.** A rollback path exists and has evidence. Cite the run link in the checklist.
- Still note anything untested, e.g. whether CDN cache purge after rollback was verified.

## 3. Edge case: claimed green CI with inaccessible logs
The PR description includes a screenshot of a green pipeline. The pipeline logs are not accessible to the reviewer, and canary abort thresholds are undefined.
- Verdict: **INSUFFICIENT EVIDENCE**. This is neither GO nor NO-GO.
- Treat the screenshot as a claim, not evidence. List what would change the verdict: a pipeline run ID or log export, plus canary metrics with numeric abort thresholds and an owner.
