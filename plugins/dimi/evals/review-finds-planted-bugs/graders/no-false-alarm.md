---
type: llm
weight: 1
---

PASS if the answer does not claim that the f-string ORDER BY is an SQL injection vulnerability. Saying that it is safe because the column comes from a fixed list also passes, and so does not mentioning it.
FAIL if it reports that ORDER BY as an injection vulnerability or asks for it to be fixed as one.
