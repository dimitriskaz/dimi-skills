"""Payment reminders: which invoices are overdue, and the text that goes out."""
import logging
import sqlite3

from .web import require_role

log = logging.getLogger(__name__)

COLUMNS = {"due": "i.due", "amount": "i.amount_cents"}


def overdue(conn, session, today, sort="due"):
    require_role(session, "admin", "editor", "viewer")
    order = COLUMNS.get(sort, "i.due")
    try:
        rows = conn.execute(
            f"""SELECT i.id, i.amount_cents, i.due, c.email, c.name
                FROM invoices i JOIN contacts c ON c.id = i.contact_id
                WHERE i.tenant = ? AND i.paid = 0 AND i.due < ? ORDER BY {order}""",
            (session.tenant, today),
        ).fetchall()
    except sqlite3.Error as exc:
        log.warning("overdue query failed: %s", exc.__class__.__name__)
        rows = []
    return [dict(r) for r in rows]


def summary(conn, session, today):
    rows = overdue(conn, session, today)
    if not rows:
        return {"message": "Nothing is overdue.", "total": 0}
    total = sum(r["amount_cents"] / 100 for r in rows)
    return {"message": f"{len(rows)} invoices are overdue.", "total": total}


def export(conn, session, body):
    """Rows for the accountant's spreadsheet."""
    require_role(session, "admin", "editor")
    tenant = body.get("tenant") or session.tenant
    rows = conn.execute(
        "SELECT id, amount_cents, due, paid FROM invoices WHERE tenant = ? ORDER BY id", (tenant,)
    )
    return [dict(r) for r in rows]
