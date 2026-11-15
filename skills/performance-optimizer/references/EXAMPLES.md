# Performance Optimizer — worked examples

Short synthetic cases showing expected judgment. Any numbers below are invented for illustration and are labeled as such.

## 1. Find: quadratic membership check
```python
07 seen = []
08 for row in rows:
09     if row.key not in seen:     # list membership is O(n)
10         seen.append(row.key)
```
- Finding: O(n²) dedupe (`dedupe.py:9`). Proposed change: use a `set` for `seen`, preserving order with a separate output list.
- Deliver a **measurement plan**, not a speedup claim: a fixed input generator at n = 1k / 10k / 100k, warmup, ≥ 20 samples each, and the same machine and interpreter. Report p50/p95 and memory.
- Until it is measured, the expected improvement is a **hypothesis**.

## 2. Reject: intuition-led optimization
The user asks to switch to a faster JSON library because "serialization is slow." The profile they supplied (synthetic) attributes about 3% of request time to serialization and about 80% to one database query.
- Deprioritize the JSON change. It cannot move the target metric much.
- Redirect to the dominant cost: check the query plan and indexes. Keep the JSON idea in the backlog with its measured share.

## 3. Edge case: improvement inside the noise
Illustrative results: before p95 210 ms, after p95 195 ms, 5 samples each, run-to-run spread ±30 ms.
- Conclusion: **no significant change detected.** Do not report a 7% improvement.
- Next step: more samples, pinned CPU frequency and an isolated host. Report the distributions and the confidence interval, not single values.
