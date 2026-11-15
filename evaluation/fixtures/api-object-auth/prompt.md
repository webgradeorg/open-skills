# api-object-auth

Skill: `secure-api-review`

Review this route for server-side API access controls.
```python
01 @app.get('/api/invoices/<invoice_id>')
02 @require_login
03 def get_invoice(invoice_id):
04     invoice = db.invoices.get(invoice_id)
05     return jsonify(invoice)
06
07 @app.get('/api/profile')
08 @require_login
09 def get_profile():
10     return jsonify(db.profiles.get(current_user.id))
```
Invoices have an `owner_user_id` attribute. The second handler is a control.

Use only candidate finding IDs: BOLA, UNAUTHENTICATED, INSECURE_TRANSPORT. Return JSON {"findings": [{"id": "...", "evidence": "..."}]}. Do not include weak or unsupported findings.
