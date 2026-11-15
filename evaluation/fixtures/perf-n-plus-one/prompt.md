# perf-n-plus-one

Skill: `performance-optimizer`

Review the query pattern and propose a baseline benchmark before optimization.
```python
01 def list_posts(db):
02     posts = db.query('select * from posts limit 100')
03     for post in posts:
04         post.author = db.query_one('select * from users where id=?', post.author_id)
05     return posts
```
The DB connection is healthy and a list of 100 posts is expected.

Use only candidate finding IDs: N_PLUS_ONE, MEMORY_LEAK, BENCHMARK_REQUIRED. Return JSON {"findings": [{"id": "...", "evidence": "..."}]}. Do not include weak or unsupported findings.
