import unittest

from shop import invoice


class InvoiceTests(unittest.TestCase):
    def test_standard_order(self):
        order = {"id": 1, "region": "us", "tier": "standard", "lines": {"desk": 1, "lamp": 2}}
        self.assertEqual(invoice.total(order), 31000)


if __name__ == "__main__":
    unittest.main()
