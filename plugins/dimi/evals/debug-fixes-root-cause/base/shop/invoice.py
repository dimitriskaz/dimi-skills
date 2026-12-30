from .discounts import rates_for


def total(order):
    rates = rates_for(order["region"], order["tier"])
    return sum(rates[code] * count for code, count in order["lines"].items())


def run_batch(orders):
    return [{"id": o["id"], "total": total(o)} for o in orders]
