from .rates import load_rates


def price_list(region):
    """What the public price page shows."""
    return sorted(load_rates(region).items())
