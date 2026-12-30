CREATE TABLE connections (id INTEGER PRIMARY KEY, tenant TEXT, vendor TEXT, token TEXT);
CREATE TABLE contacts (id INTEGER PRIMARY KEY, tenant TEXT, connection_id INTEGER, external_id TEXT, email TEXT,
    archived INTEGER NOT NULL DEFAULT 0, UNIQUE (tenant, connection_id, external_id));
CREATE TABLE deals (id INTEGER PRIMARY KEY, tenant TEXT, title TEXT);
