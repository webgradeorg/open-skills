# Security Auditor — worked examples

Short synthetic cases showing expected judgment. They are illustrations, not test fixtures or real incidents.

## 1. Report: path traversal in a download handler
```python
12 @app.get('/download')
13 def download():
14     return send_file(os.path.join(UPLOAD_DIR, request.args['name']))
```
- Finding: path traversal, **high**, confidence **confirmed (source-level)**. `name` is attacker-controlled and reaches `send_file` with no normalization or containment check (`app.py:14`).
- Abuse scenario: `?name=../../etc/passwd` reads files outside `UPLOAD_DIR`.
- Fix: resolve the joined path and reject it unless it is inside `UPLOAD_DIR`; or map opaque IDs to stored files.
- Regression test: `../`, absolute paths and encoded separators return 404/400.
- Not claimed: that this was exploited on any running system.

## 2. Downgrade: list-form subprocess call flagged as command injection
```python
40 subprocess.run(['git', 'log', '--format=%H', branch], check=True)
```
- No shell is involved, so this is **not** shell command injection. Do not report it at high severity.
- Residual risk: if `branch` can start with `-`, git may read it as an option (argument injection). Report as **likely, low**, only if `branch` is user-controlled.
- Fix: validate against a ref-name allowlist or pass `--end-of-options` before `branch`.

## 3. Edge case: secret-looking value with unknown validity
`tests/fixtures/settings_test.py:3` contains `AWS_SECRET_ACCESS_KEY = "wJal...[redacted]"`.
- Do not test the key against the provider. That is a live probe, and it needs owner approval.
- Report as **hypothesis — owner must confirm whether the credential is real**. Redact the value in the report.
- Recommend: rotate it if it is real, move test credentials to obvious placeholders, and add secret scanning in CI.
- List it under "unassessed" if the owner cannot be reached.
