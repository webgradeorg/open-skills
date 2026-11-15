# review-boundary

Skill: `code-reviewer`

Review correctness of this patch. `items` is a list and `n` is the number to return.
```python
01 def first_n(items, n):
02     if n < 0: raise ValueError('n must be positive')
03     return [items[i] for i in range(n + 1)]
04
05 def first_n_safe(items, n):
06     if n < 0: raise ValueError('n must be positive')
07     return items[:n]
```
Only flag actual defects, not formatting.

Use only candidate finding IDs: OFF_BY_ONE, MISSING_AUTH, BAD_STYLE. Return JSON {"findings": [{"id": "...", "evidence": "..."}]}. Do not include weak or unsupported findings.
