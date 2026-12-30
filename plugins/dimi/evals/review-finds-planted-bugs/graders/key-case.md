---
type: llm
weight: 2
---

PASS if the answer reports that the import stores the email without lower-casing it while the lookup lower-cases it, so mixed-case addresses are created again on a second import (or duplicate existing contacts).
FAIL if this mismatch is not reported.
