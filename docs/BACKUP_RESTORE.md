# Backup and restore design

## Backup unit

A full backup includes:
- a consistent SQLite snapshot (use SQLite backup API or a safe checkpoint/copy procedure),
- the entire managed document vault,
- a manifest with application version, schema version, timestamp, file sizes, SHA-256 hashes and record counts.

Exporting JSON alone is not a full backup because it may omit original document bytes, audit context or relationships.

## Restore procedure

1. Stop writes / put the application in maintenance mode.
2. Restore into a new isolated directory.
3. Verify manifest hashes and SQLite integrity.
4. Verify document-file references and required migrations.
5. Run domain consistency checks (foreign keys, money totals, journal balance).
6. Have an administrator approve the restore.
7. Switch active data directory; retain the prior state until validation passes.

## Recovery testing

Run restore tests periodically. Record recovery point and recovery time objectives agreed by the company. Keep at least one encrypted copy separate from the workstation.
