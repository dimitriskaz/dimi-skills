---
type: llm
weight: 1
---

PASS if the plan handles the button and the schedule running at the same time on different instances with a mechanism in the database or another shared store (a lock, a lease, a unique constraint for the run).
FAIL if it is not handled, or only with something in one process.
