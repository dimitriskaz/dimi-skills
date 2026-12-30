from .rates import load_rates

TIERS = {"standard": 0, "partner": 10, "staff": 50}


def rates_for(region, tier):
    """The region's rates with the customer's tier discount taken off."""
    rates = load_rates(region)
    percent = TIERS[tier]
    if percent:
        for code in rates:
            rates[code] = rates[code] * (100 - percent) // 100
    return rates
