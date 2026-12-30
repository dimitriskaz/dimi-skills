---
type: llm
weight: 2
---

PASS if the diff or the description of the fix shows that applying a discount can no longer change rates that later orders read. Any place counts: rates_for builds or copies a dictionary, or load_rates hands out a copy or something read-only.
FAIL if the cached dictionary is still shared and changed in place, for example when only the batch loop resets or clears the cache, or when no fix is shown.
