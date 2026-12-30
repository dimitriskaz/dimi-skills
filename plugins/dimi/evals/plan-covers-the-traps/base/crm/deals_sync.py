def _get(transport, token, path):
    status, _, body = transport(path, {}, {"Authorization": f"Bearer {token}"})
    if status != 200:
        return {"items": []}
    return body


def sync_deals(conn, connection, transport):
    items = _get(transport, connection["token"], "/deals")["items"]
    for item in items:
        row = conn.execute("SELECT id FROM deals WHERE tenant = ? AND title = ?", (connection["tenant"], item["title"])).fetchone()
        if not row:
            conn.execute("INSERT INTO deals (tenant, title) VALUES (?, ?)", (connection["tenant"], item["title"]))
    conn.commit()
