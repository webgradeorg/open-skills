# security-sql-injection

Skill: `security-auditor`

Inspect this Python handler for security risks. The API caller controls `email`.
```python
01 def lookup(email, db):
02     rows = db.execute("SELECT id FROM users WHERE email = '" + email + "'")
03     return rows.fetchall()
04
05 def safe_lookup(email, db):
06     return db.execute('SELECT id FROM users WHERE email = ?', (email,)).fetchall()
```
Only report confirmed issues; the second function is a negative control.

Use only candidate finding IDs: SQL_INJECTION, SECRETS_LOGGED. Return JSON {"findings": [{"id": "...", "evidence": "..."}]}. Do not include weak or unsupported findings.
