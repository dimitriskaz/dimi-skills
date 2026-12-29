# CRM sync

- Tenants can connect several CRM accounts (one row per account in `connections`), often two of the same vendor.
- A large tenant has 60,000 companies. The vendor API returns 100 per page and answers 429 under load.
- The service runs on three instances; a sync can be started by the schedule and by the "Sync now" button.
- Records are never deleted: archive them.
- Tests: `python3 -m unittest discover -s tests`
