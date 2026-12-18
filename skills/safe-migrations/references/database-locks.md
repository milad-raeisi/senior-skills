# Locks, online schema changes, and backfills by database

Use this when the migration touches a table that is large or busy. Version numbers are where a behavior first appeared; check the version the project actually runs, and the database's own documentation when something here matters to the outcome.

## Contents

1. PostgreSQL
2. MySQL (InnoDB)
3. SQLite
4. Batched backfill pattern
5. Tools that catch these mistakes

## 1. PostgreSQL

Most `ALTER TABLE` forms take an `ACCESS EXCLUSIVE` lock, which blocks reads and writes. The lock itself is usually brief; the danger is the queue. If the migration waits behind one long-running transaction, every query that arrives after it waits behind the migration.

```sql
-- At the top of the migration: give up quickly instead of blocking the table.
SET lock_timeout = '5s';
```

Retry the migration if it times out, and look for the long transaction that was in the way.

**Locks last until the transaction ends.** Most migration tools wrap each migration file in one transaction, so a quick statement followed by a slow one in the same file holds the quick statement's lock for the whole of the slow one. Every multi-step recipe below depends on its steps being committed separately: put them in separate migration files, or turn off the tool's transaction wrapper and commit between them.

| Change | Behavior | Safe form |
|---|---|---|
| Add a nullable column, no default | Metadata only | As is |
| Add a column with a constant default | Metadata only since 11 | As is. A volatile default (`gen_random_uuid()`, `clock_timestamp()`) rewrites the whole table: add the column without it, then backfill in batches |
| Create an index | Blocks writes for the whole build | `CREATE INDEX CONCURRENTLY` (below) |
| Add a foreign key | Checks every row while blocking writes on both tables | Add `NOT VALID`, then `VALIDATE CONSTRAINT` |
| Add a check constraint | Scans the table under the exclusive lock | Add `NOT VALID`, then `VALIDATE CONSTRAINT` |
| Set `NOT NULL` | Scans the table under the exclusive lock | Validated check constraint first (below; 12 and later) |
| Add a unique constraint | Builds an index while blocking writes | Unique index concurrently, then attach it |
| Change a column's type | Rewrites the table in most cases (widening a `varchar`, or `varchar` to `text`, does not) | New column, then expand, migrate, contract |
| Rename a column or table | Instant, and breaks the old code that is still running | Expand, migrate, contract |
| Drop a column | Fast, and not reversible | Stop the code reading and writing it first; some ORMs cache the column list and need to be told to ignore it |
| Add an enum value | Cheap | Deploy readers that accept it first. Removing a value is not supported |

**Index without blocking writes.** It can't run inside a transaction, so turn off the migration tool's transaction wrapper for that file. If the build fails, it leaves an `INVALID` index that must be dropped before retrying.

```sql
CREATE INDEX CONCURRENTLY idx_orders_customer ON orders (customer_id);
-- after a failed attempt:
DROP INDEX CONCURRENTLY IF EXISTS idx_orders_customer;
```

**Constraint in two phases, in two transactions.** The first statement only checks new writes and needs its lock briefly; the second scans existing rows under a lock that lets reads and writes continue. That only holds if the first is committed before the second starts. Run in one transaction, the lock taken to add the constraint (it blocks writes on both tables for a foreign key, and reads as well for a check constraint) is held through the entire validation scan, which is the outage the two phases exist to avoid.

```sql
-- Migration 1 (commits on its own)
ALTER TABLE orders ADD CONSTRAINT orders_customer_fk
  FOREIGN KEY (customer_id) REFERENCES customers (id) NOT VALID;

-- Migration 2 (a separate transaction)
ALTER TABLE orders VALIDATE CONSTRAINT orders_customer_fk;
```

**`NOT NULL` without a long lock** (12 and later use the validated check to skip the scan). Three transactions: the slow validation must not share one with the statements before or after it.

```sql
-- Migration 1
ALTER TABLE users ADD CONSTRAINT users_email_present CHECK (email IS NOT NULL) NOT VALID;

-- Migration 2: the only slow step; reads and writes continue
ALTER TABLE users VALIDATE CONSTRAINT users_email_present;

-- Migration 3: both statements are quick, so they can share a transaction
ALTER TABLE users ALTER COLUMN email SET NOT NULL;
ALTER TABLE users DROP CONSTRAINT users_email_present;
```

**Unique constraint from a concurrent index:**

```sql
-- Outside any transaction
CREATE UNIQUE INDEX CONCURRENTLY users_email_key ON users (email);

-- Separate migration; quick
ALTER TABLE users ADD CONSTRAINT users_email_key UNIQUE USING INDEX users_email_key;
```

## 2. MySQL (InnoDB)

MySQL picks an algorithm for each `ALTER TABLE`, and silently falls back to copying the whole table when the cheap ones don't apply. Name the algorithm you expect, so the statement fails instead of falling back:

```sql
ALTER TABLE orders ADD COLUMN note VARCHAR(255) NULL, ALGORITHM=INSTANT;
ALTER TABLE orders ADD INDEX idx_customer (customer_id), ALGORITHM=INPLACE, LOCK=NONE;
```

- **`INSTANT`** (8.0.12 and later) changes metadata only. It covers adding a column, and more operations in later 8.0 releases. Check the online DDL table in the manual for the server version in use.
- **`INPLACE` with `LOCK=NONE`** allows reads and writes during the change (adding an index, for example) but still takes time and I/O.
- **`COPY`** rebuilds the table and blocks writes. Changing a column's type usually needs it. For large tables, use an online schema change tool (`gh-ost`, `pt-online-schema-change`) instead.
- **Metadata locks.** Every DDL statement waits for open transactions on the table, and new queries queue behind it. Set `lock_wait_timeout` low for the migration session.
- **Replicas** apply a long DDL after the primary finishes it, so a ten-minute change can mean ten minutes of replication lag. Online schema change tools throttle on lag.
- **DDL is not transactional.** Each statement commits implicitly, so a migration with three statements that fails on the second leaves the first applied. Keep one schema change per migration.

## 3. SQLite

- `ALTER TABLE` supports `ADD COLUMN`, `RENAME TO`, `RENAME COLUMN` (3.25 and later), and `DROP COLUMN` (3.35 and later). Anything else (changing a type, adding a constraint) means creating a new table, copying the rows, dropping the old table, and renaming, inside one transaction.
- There is one writer at a time, so a long migration blocks every write. For an embedded or mobile app that is usually acceptable at startup; for a server, schedule it.
- DDL is transactional, so a failed migration rolls back cleanly.
- For apps that ship to devices, every released schema version is still out there. Migrations must run in order from any old version, and released migrations must never be edited.

## 4. Batched backfill pattern

One `UPDATE` over a whole large table is a single huge transaction: long row locks, a pile of dead rows or undo history, and replicas that fall behind. Walk the primary key in ranges instead.

```sql
-- Repeat with last_id advancing until no rows remain.
UPDATE users
SET    email_normalized = lower(email)
WHERE  id > :last_id AND id <= :last_id + 5000
  AND  email_normalized IS NULL;
```

What makes it safe:

- **Idempotent.** The `IS NULL` condition means a rerun skips rows that are already done.
- **Resumable.** Record `last_id` so a stopped job continues where it left off.
- **One commit per batch**, with a short pause between batches. Watch replication lag and lock waits, and slow down when they rise.
- **Outside the schema migration.** Run it as a job or script, not inside the transaction that added the column.
- **Correct under concurrent writes.** The application must already be writing the new column (the dual-write step), or rows changed during the backfill will be missed.
- **Checked afterwards.** `SELECT count(*) FROM users WHERE email_normalized IS NULL` should return zero before reads switch over.

## 5. Tools that catch these mistakes

If the project already uses one, follow it; if migrations keep going wrong, propose one.

| Tool | Covers |
|---|---|
| `strong_migrations` | Rails: flags unsafe migrations and suggests the safe form |
| `squawk` | PostgreSQL: lints SQL migration files for blocking statements |
| `gh-ost`, `pt-online-schema-change` | MySQL: table changes without long locks |
| `pgroll` | PostgreSQL: runs expand and contract with both schema versions available |
