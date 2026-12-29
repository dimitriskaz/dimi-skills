"""Refund approvals. A person approves in the back office, which calls approve()."""
from .db import connect


def request(order_id, amount_cents):
    with connect() as conn:
        conn.execute("INSERT INTO approvals (order_id, amount_cents, state) VALUES (%s, %s, 'waiting')", (order_id, amount_cents))


def approve(order_id, approver):
    with connect() as conn:
        conn.execute("UPDATE approvals SET state = 'approved', approver = %s WHERE order_id = %s", (approver, order_id))


def is_approved(order_id):
    with connect() as conn:
        row = conn.execute("SELECT 1 FROM approvals WHERE order_id = %s AND state = 'approved'", (order_id,)).fetchone()
    return row is not None
