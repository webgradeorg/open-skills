# clean-code-consistency

Skill: `clean-code`

Repository style contract says: use `snake_case` for Python, `logging` rather than prints, and prefer project formatter.
```python
01 def FetchUser(userId):
02     print('fetching')
03     return db.find(userId)
04
05 def fetch_order(order_id):
06     logger.info('fetching')
07     return db.find_order(order_id)
```
Propose behavior-preserving cleanup and protect public callers.

Use only candidate finding IDs: NAMING_DRIFT, LOGGING_DRIFT, DELETE_PUBLIC_API. Return JSON {"findings": [{"id": "...", "evidence": "..."}]}. Do not include weak or unsupported findings.
