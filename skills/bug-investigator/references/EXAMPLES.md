# Bug Investigator — worked examples

Short synthetic cases showing expected judgment. They are illustrations, not test fixtures or real incidents.

## 1. Find: flaky test caused by a local-vs-UTC date mismatch
`test_daily_report` fails only when CI runs between 00:00 and 05:00 UTC.
```python
14 def report_day():
15     return date.today()        # server local time (America/New_York)
```
The DB filter uses `CURRENT_DATE`, which is UTC.
- Reproduce: freeze the clock at `2026-03-01T02:00Z` with `TZ=America/New_York` → app day 02-28, DB day 03-01. The test fails every time.
- Root cause: **confirmed after reproduction**. The day boundary is computed in two different timezones.
- Fix: derive the day in UTC (or pass it explicitly). Regression test: frozen clocks on both sides of midnight UTC.

## 2. Reject: correlated signal mistaken for the cause
Crash logs show `connection reset by peer` just before each worker crash. It is tempting to blame the network.
- Check the base rate: resets appear at the same rate in healthy hours and on workers that never crash.
- Record it in the hypothesis log as **disconfirmed (correlated, not causal)**. Keep investigating the crash path itself.
- Do not report "network instability" as the root cause.

## 3. Edge case: production-only crash that cannot be reproduced
A partial stack trace from production, no access to production, and no local reproduction after the documented steps.
- Do **not** claim a confirmed root cause. Rank hypotheses with the evidence for and against each.
- Ask for: the exact build/version, a sanitized full trace or core dump, input shape, and config differences from staging.
- Propose flag-guarded diagnostic logging, to be added only with owner approval. Never change production state to test a theory.
