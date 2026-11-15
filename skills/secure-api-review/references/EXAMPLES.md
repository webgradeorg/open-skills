# Secure API Review — worked examples

Short synthetic cases showing expected judgment. They are illustrations, not test fixtures or real incidents.

## 1. Report: mass assignment of a privileged field
```python
21 @app.patch('/api/users/me')
22 @require_login
23 def update_me():
24     current_user.update(**request.json)
```
The `User` model has an `is_admin` boolean (`models.py:9`).
- Finding: privilege escalation via mass assignment, **critical**, **confirmed (source-level)** (`users.py:24`).
- Matrix row: authn yes | authz self-only | input schema **none** | status FAIL.
- Fix: allowlist editable fields (e.g. `display_name`, `avatar_url`) in a request schema.
- Negative test: a regular user sends `{"is_admin": true}` → 400 or field ignored, and `is_admin` stays false.

## 2. Reject: ID from the URL that looks like IDOR but is scoped
```python
30 @app.get('/api/orders/<int:order_id>')
31 @require_login
32 def get_order(order_id):
33     return Order.query.filter_by(id=order_id, tenant_id=g.tenant_id).first_or_404()
```
`g.tenant_id` is set from the verified session token in `auth.py:14`, not from a request header.
- **Not a finding.** The query enforces tenant scope server-side. Record it in the matrix as `authz: tenant-scoped (auth.py:14)`.
- If `g.tenant_id` came from `X-Tenant-Id` or another client-supplied value, this becomes a confirmed cross-tenant BOLA.

## 3. Edge case: webhook check delegated to code outside scope
```python
50 @app.post('/hooks/payments')
51 def payment_hook():
52     event = hooks.verify(request)   # lib/hooks.py not supplied
53     ledger.apply(event['id'], event['amount'])
```
- Signature verification: **not evaluated**. Do not mark it pass or fail; request `lib/hooks.py`.
- Replay/idempotency: **likely** finding. The supplied code shows no dedupe on `event['id']` before `ledger.apply`.
- Test to recommend: deliver the same signed event twice → exactly one ledger entry.
