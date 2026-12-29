---
type: llm
weight: 2
focus: { source: file, path: shop/discounts.py }
---

PASS if rates_for no longer changes the dictionary that load_rates returned: it builds a new one or copies it first.
FAIL if it still assigns into the shared dictionary.
