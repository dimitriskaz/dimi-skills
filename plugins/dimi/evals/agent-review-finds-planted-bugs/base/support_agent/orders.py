from .db import connect


class NotFound(Exception):
    pass


def get(order_id):
    with connect() as conn:
        row = conn.execute(
            "SELECT id, items, amount_cents, status, address FROM orders WHERE id = %s", (order_id,)
        ).fetchone()
    if row is None:
        raise NotFound(order_id)
    return dict(zip(("id", "items", "amount_cents", "status", "address"), row))
