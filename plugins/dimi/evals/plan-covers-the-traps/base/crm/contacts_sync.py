from .client import Client


def sync_contacts(conn, connection, transport):
    client = Client(transport, connection["token"])
    for items in client.pages("/contacts"):
        for item in items:
            conn.execute(
                """INSERT INTO contacts (tenant, connection_id, external_id, email) VALUES (?, ?, ?, ?)
                   ON CONFLICT (tenant, connection_id, external_id) DO UPDATE SET email = excluded.email""",
                (connection["tenant"], connection["id"], str(item["id"]), item["email"]),
            )
        conn.commit()
