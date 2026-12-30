import functools
import json
from pathlib import Path


@functools.lru_cache(maxsize=None)
def load_rates(region):
    """Price per unit in cents, by product code."""
    return json.loads((Path(__file__).parent / "rates.json").read_text())[region]
