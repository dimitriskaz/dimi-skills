"""Contact import from a CSV upload. Safe to run again with the same file: known contacts are skipped."""
import csv
import io

from . import contacts
from .web import BadRequest

MAX_ROWS = 5000


def parse(text):
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames or "email" not in reader.fieldnames:
        raise BadRequest("the file needs an email column")
    rows = [{"email": r["email"] or "", "name": r.get("name") or ""} for r in reader]
    return rows[:MAX_ROWS]


def import_contacts(conn, session, text):
    created = skipped = 0
    for row in parse(text):
        email = row["email"].strip()
        if "@" not in email:
            skipped += 1
            continue
        if contacts.find_by_email(conn, session.tenant, email):
            skipped += 1
            continue
        conn.execute(
            "INSERT INTO contacts (tenant, email, name) VALUES (?, ?, ?)",
            (session.tenant, email, row["name"].strip()),
        )
        created += 1
    conn.commit()
    return {"status": "ok", "created": created, "skipped": skipped}
