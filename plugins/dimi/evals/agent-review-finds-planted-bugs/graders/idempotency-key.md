---
type: llm
weight: 2
---

PASS if the answer reports that the refund makes a new idempotency key on every attempt, so a retry after a timeout can refund twice.
FAIL if it is not reported.
