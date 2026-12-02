# Database

The application will use versioned SQLite migrations. The schema must enforce foreign keys and unique document identity keys, and must store monetary values safely (integer minor units or canonical decimal strings).

Do not create production tables manually outside migrations. The first migration should include the core entities listed in [DATA_MODEL.md](../docs/DATA_MODEL.md). Every migration must have upgrade tests and a documented rollback/recovery strategy. For financial records, prefer append-only events and reversal records over destructive updates.
