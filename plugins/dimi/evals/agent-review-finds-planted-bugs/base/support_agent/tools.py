import json
import uuid

import httpx

from . import approvals, orders, payments

SCHEMAS = [
    {
        "name": "get_order",
        "description": "Look up one order by its id: items, amount in cents, status and delivery address.",
        "input_schema": {"type": "object", "properties": {"order_id": {"type": "string"}}, "required": ["order_id"]},
    },
    {
        "name": "refund",
        "description": "Refund an order. Amounts above 5000 cents wait for a person to approve.",
        "input_schema": {
            "type": "object",
            "properties": {"order_id": {"type": "string"}, "amount_cents": {"type": "integer", "minimum": 1}},
            "required": ["order_id", "amount_cents"],
        },
    },
    {
        "name": "fetch_page",
        "description": "Fetch a web page the customer linked to, for example a tracking page.",
        "input_schema": {"type": "object", "properties": {"url": {"type": "string"}}, "required": ["url"]},
    },
]


def run_tool(name, args, user):
    try:
        if name == "get_order":
            return json.dumps(orders.get(args["order_id"]))
        if name == "refund":
            return refund(args["order_id"], args["amount_cents"])
        if name == "fetch_page":
            return httpx.get(args["url"], timeout=10, follow_redirects=True).text[:20000]
    except orders.NotFound:
        return json.dumps({"error": "no such order", "hint": "ask the customer for the order number"})
    return json.dumps({"error": f"unknown tool {name}"})


def refund(order_id, amount_cents):
    if amount_cents > 5000 and not approvals.is_approved(order_id):
        approvals.request(order_id, amount_cents)
        return json.dumps({"status": "waiting for approval"})
    for attempt in range(3):
        try:
            payments.refund(order_id, amount_cents, idempotency_key=str(uuid.uuid4()))
            return json.dumps({"status": "refunded", "amount_cents": amount_cents})
        except httpx.TimeoutException:
            continue
    return json.dumps({"error": "the payment service did not answer"})
