import unittest

from ledger import contacts, db
from ledger.web import BadRequest, Session


class ContactTests(unittest.TestCase):
    def setUp(self):
        self.conn = db.connect()
        self.session = Session("acme", "editor")

    def test_create_refuses_duplicate(self):
        contacts.create_contact(self.conn, self.session, {"email": "a@x.test", "name": "A"})
        with self.assertRaises(BadRequest):
            contacts.create_contact(self.conn, self.session, {"email": " A@x.test", "name": "A"})


if __name__ == "__main__":
    unittest.main()
