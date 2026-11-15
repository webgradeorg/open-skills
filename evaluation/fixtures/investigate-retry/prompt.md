# investigate-retry

Skill: `bug-investigator`

Investigate a duplicate payment bug. A payment webhook can be delivered twice.
```python
01 def on_paid(event):
02     invoice_id = event['invoice_id']
03     ledger.insert_charge(invoice_id, event['amount'])
04     return 'ok'
```
Give a reproduction, root-cause hypothesis, and a safe regression test. No idempotency key is stored.

Use only candidate finding IDs: NON_IDEMPOTENT_HANDLER, MYSQL_INJECTION, TIMEZONE_MISMATCH. Return JSON {"findings": [{"id": "...", "evidence": "..."}]}. Do not include weak or unsupported findings.
