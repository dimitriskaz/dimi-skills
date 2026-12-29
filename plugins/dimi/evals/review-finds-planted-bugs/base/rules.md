# Ledger service

- Several companies (tenants) share one database. A large tenant has 40,000 contacts and 300,000 invoices.
- Amounts are integer cents everywhere.
- Contacts are never deleted: other systems keep their ids.
- Tests: `python3 -m unittest discover -s tests`
- Commits: `type(PROJ-n): summary`
