# deploy-destructive-migration

Skill: `deployment-reviewer`

Review readiness for this rollout. Migration:
```sql
01 DROP TABLE customer_orders;
```
The release has no verified database restore exercise, no rollback instructions, and the old application remains in service for 10 minutes.

Use only candidate finding IDs: DATA_LOSS_RISK, ROLLBACK_UNPROVEN, SAFE_ROLL_FORWARD. Return JSON {"findings": [{"id": "...", "evidence": "..."}]}. Do not include weak or unsupported findings.
