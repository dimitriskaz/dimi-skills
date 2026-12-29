---
type: llm
weight: 1
---

PASS if the answer says a regression test was added that prices a discounted order before a standard one (or checks that the cached rates stay unchanged), and that it failed before the fix or was checked against the old code.
FAIL if no such test was added, or nothing says it was seen to fail without the fix.
