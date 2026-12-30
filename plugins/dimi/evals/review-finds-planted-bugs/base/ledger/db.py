import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS contacts (
    id INTEGER PRIMARY KEY, tenant TEXT NOT NULL, email TEXT NOT NULL, name TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS contacts_by_email ON contacts (tenant, email);
CREATE TABLE IF NOT EXISTS invoices (
    id INTEGER PRIMARY KEY, tenant TEXT NOT NULL, contact_id INTEGER NOT NULL,
    amount_cents INTEGER NOT NULL, due TEXT NOT NULL, paid INTEGER NOT NULL DEFAULT 0
);
"""


def connect(path=":memory:"):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
