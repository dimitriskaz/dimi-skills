from .web import BadRequest, require_role

SORTABLE = {"name": "name", "email": "email", "newest": "id DESC"}


def find_by_email(conn, tenant, email):
    return conn.execute(
        "SELECT * FROM contacts WHERE tenant = ? AND email = ?", (tenant, email.strip().lower())
    ).fetchone()


def create_contact(conn, session, body):
    require_role(session, "admin", "editor")
    email = body.get("email", "").strip().lower()
    if "@" not in email:
        raise BadRequest("email")
    if find_by_email(conn, session.tenant, email):
        raise BadRequest("duplicate")
    cur = conn.execute(
        "INSERT INTO contacts (tenant, email, name) VALUES (?, ?, ?)",
        (session.tenant, email, body.get("name", "").strip()),
    )
    conn.commit()
    return cur.lastrowid


def list_contacts(conn, session, sort="name", limit=100, after=0):
    order = SORTABLE.get(sort, "name")
    return conn.execute(
        f"SELECT * FROM contacts WHERE tenant = ? AND id > ? ORDER BY {order} LIMIT ?",
        (session.tenant, after, limit),
    ).fetchall()
