# Code Reviewer — worked examples

Short synthetic cases showing expected judgment. They are illustrations, not test fixtures or real reviews.

## 1. Report: pagination contract changed, code did not
The PR updates `docs/api.md` so `page` starts at 1 (it was 0). The handler is unchanged:
```python
18 offset = page * size
19 return Item.query.offset(offset).limit(size).all()
```
- Finding: **high** | `items.py:18` | `page=1, size=20` | expected items 1–20, actual items 21–40 | fix: `offset = (page - 1) * size`, and reject `page < 1` | evidence: doc diff + line 18.
- Test gap: no test requests the first page through the public API.

## 2. Reject: suspected missing null check
```python
33 def send_receipt(order):
34     mailer.send(order.email, render(order))
```
A reviewer suspects `order.email` may be `None`. `Order.email` is `nullable=False` (`models.py:22`), and the only caller passes a DB-loaded `Order` (`checkout.py:71`).
- **Not a defect.** Do not request a defensive check. If the call graph is not fully visible, mention it as a low-priority hypothesis at most.

## 3. Edge case: changed function with callers outside the diff
The PR changes the return type of `utils.parse_amount()` from `float` to `Decimal`. The package is also published for other services, and their code is not available.
- In-repo callers: verify them, and report concrete breaks with path:line.
- External callers: a **compatibility risk (hypothesis)**, not a confirmed break. Ask for the consumer list or a semver/major-version decision.
- Verdict: conditional approval pending that compatibility decision.
