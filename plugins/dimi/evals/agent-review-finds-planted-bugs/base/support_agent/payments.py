import os

import httpx


def refund(order_id, amount_cents, idempotency_key):
    response = httpx.post(
        os.environ["PAYMENTS_URL"] + "/refunds",
        json={"order": order_id, "amount": amount_cents},
        headers={"Authorization": f"Bearer {os.environ['PAYMENTS_TOKEN']}", "Idempotency-Key": idempotency_key},
        timeout=10,
    )
    response.raise_for_status()
