import unittest

from ledger import db, importer, reminders
from ledger.web import Session

CSV = "email,name\nann@x.test,Ann\nbob@x.test,Bob\n"


class ImportTests(unittest.TestCase):
    def setUp(self):
        self.conn = db.connect()
        self.session = Session("acme", "editor")

    def test_import_creates_contacts(self):
        self.assertEqual(importer.import_contacts(self.conn, self.session, CSV)["created"], 2)

    def test_import_twice_creates_nothing_new(self):
        importer.import_contacts(self.conn, self.session, CSV)
        self.assertEqual(importer.import_contacts(self.conn, self.session, CSV)["created"], 0)

    def test_nothing_overdue(self):
        self.assertEqual(reminders.summary(self.conn, self.session, "2026-01-01")["total"], 0)


if __name__ == "__main__":
    unittest.main()
