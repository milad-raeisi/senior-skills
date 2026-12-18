---
name: safe-migrations
description: Change database schemas, stored data, and other shared contracts (API fields, event payloads, config keys, queue messages) without downtime, data loss, or a broken rollback. Use when writing or reviewing a migration, adding, renaming, dropping, or retyping a column or table, adding an index or constraint to a large table, backfilling data, renaming a public API field or enum value, or deploying a change where old and new code will run at the same time. Sequences the change as expand, migrate, contract, checks locking and backfill behavior, plans the rollback, and asks before any step that destroys data.
license: MIT
metadata:
  category: craft
  version: "1.3.1"
---

# Safe Migrations

Code is easy to take back: redeploy the previous version and it's as if the change never happened. Data is not. A dropped column is gone, a bad backfill has overwritten the truth, and a rollback of the code does nothing to either. Two facts shape every safe migration:

1. **Old and new code run at the same time.** During a deploy, and again during a rollback, both versions talk to the same database and exchange the same messages. Every step has to work with the version before it and the version after it.
2. **Rolling back code does not roll back data.** Whatever the new version wrote is still there when the old version comes back.

The one-step migration that works on a laptop (rename the column, update the code, done) breaks both, because on a laptop there is one process, an empty table, and nobody using it.

## Step 1: Classify the change

| Kind | Examples | How to ship it |
|---|---|---|
| **Additive** | New table; new nullable column; new optional API field; new index | One step, if nothing existing has to understand it yet. Still check locking (Step 3). |
| **Incompatible** | Rename, drop, or retype a column; tighten a constraint; change what a value means; remove an API field or enum value | Expand, migrate, contract (Step 2). Never in one deploy. |
| **Heavy** | Anything that touches every row or rebuilds an index on a large table | Batches and lock-aware statements (Step 3), whatever the kind. |

Find out how big the table is and how busy before choosing. A statement that is instant on ten thousand rows can block a hundred-million-row table for minutes. If you can't see production sizes, ask, and write the migration for the large case.

## Step 2: Expand, migrate, contract

Split an incompatible change into steps that are each compatible with their neighbors. Renaming `users.fullname` to `users.display_name`:

| # | Step | Deploy | Safe to roll back? |
|---|---|---|---|
| 1 | **Expand**: add `display_name`, nullable | Migration | Yes |
| 2 | **Dual-write**: code writes both columns, still reads `fullname` | Code | Yes |
| 3 | **Backfill** `display_name` from `fullname` in batches | Job or script | Yes (old column untouched) |
| 4 | **Verify**, then switch reads to `display_name` | Code | Yes (both columns current) |
| 5 | Stop writing `fullname` | Code | Yes, until new rows exist that only have the new column |
| 6 | **Contract**: drop `fullname` | Migration, with approval | **No** |

Each row is its own deploy. That feels slow, and it is the price of every step being undoable until the last one. Leave time between 5 and 6: once the old column is dropped, the only way back is a restore.

The same shape works for anything two versions share:

- **API fields**: add the new field and accept both; move clients over; mark the old one deprecated and watch its usage; remove it when the usage is gone.
- **Enum and status values**: readers must tolerate a new value before any writer emits it. Deploy the reading code first.
- **Events and queue messages**: messages already in flight are in the old format, and will still be arriving after the deploy. Consumers learn the new format first; producers switch afterwards.
- **Config and environment keys**: read the new key and fall back to the old one for a release, then remove the old one.

A rule of thumb covers most cases: **when adding, update readers before writers; when removing, update writers before readers.**

## Step 3: Locks and large tables

Schema changes take locks, and a lock on a busy table is an outage. The specifics differ by database, and [references/database-locks.md](references/database-locks.md) has them for PostgreSQL, MySQL, and SQLite along with a batched backfill pattern. Read it before writing a migration for a table that is large or busy. The principles that hold everywhere:

- **Set a lock timeout** so a migration that can't get its lock fails fast, instead of queueing behind a long transaction and blocking every query that arrives after it.
- **Build indexes without blocking writes** (the concurrent or online option), and know what state a failed build leaves behind.
- **Add constraints in two phases** where the database allows it: add without checking existing rows, commit, then validate in a separate transaction. In one transaction the first step's lock is held through the whole validation, and the two phases gain nothing.
- **Backfill in batches**, outside the schema-change transaction: small ranges, a commit per batch, a pause between them, safe to rerun, safe to stop and resume.
- **One concern per migration.** A schema change and a data backfill in the same transaction holds the schema lock for as long as the backfill takes.

## Step 4: Plan the rollback

For every step, answer one question: **if the code is rolled back right after this step, does the previous version still work?** If the answer is no, the step is in the wrong order or needs splitting.

- A "down" migration that drops a column also drops everything written to it since. Say so plainly; don't present it as a safe undo.
- For data, rolling forward (a new migration that fixes the problem) is usually safer than rolling back.
- Before the destructive step, make sure a backup or snapshot exists and that someone knows how long a restore takes.
- Migrations that other environments have already applied are history. Don't edit them; add a new one.

## Step 5: Verify before it matters

- Run the migration up, and down if it claims to be reversible, against a copy with realistic volume. Time it.
- Run the previous version's tests against the new schema. That is the state production is in during the deploy.
- After a backfill, check it: counts match, no rows left unconverted, spot-check values.
- Check the plans of the queries that use a new index or column on production-sized data.

"The migration ran locally on an empty database" is not evidence of any of this (see `evidence-before-claims`).

## What needs the user's approval

Writing a migration is ordinary work. These are not yours to do unasked:

- **Running anything against production or shared data.** You write and test the migration; the user or their pipeline applies it.
- **The contract step**: dropping or truncating tables or columns, deleting rows, or transforming data in a way that can't be reversed. Show what will be lost and how it could be recovered.
- **Changing a stored value's meaning or format** in place.

Everything up to the contract step is reversible, so do all of it and ask once at the end (see `finish-the-job`).

## Migration plan format

```markdown
## Migration: <what changes>

**Tables / contracts:** `users` (about 40M rows, write-heavy), `GET /users/:id` response.
**Kind:** incompatible (rename) -> expand, migrate, contract.

| # | Step | Deploy | Lock / duration | If rolled back after this |
|---|------|--------|-----------------|---------------------------|
| 1 | Add `display_name` (nullable) | migration | brief metadata lock | old code unaffected |
| 2 | Write both, read old | code | none | old code unaffected |
| 3 | Backfill in batches of 5k | job | no long locks, est. 40 min | rerunnable; old column untouched |
| 4 | Read new | code | none | both columns current |
| 5 | Stop writing old | code | none | new rows lack `fullname` |
| 6 | Drop `fullname` | migration | brief lock | **not reversible; needs approval** |

**Verified:** steps 1 to 3 on a copy with 40M rows; old test suite green against the new schema.
**Needs you:** approval for step 6, after step 5 has run for a week.
```

## Red flags

| In the diff | Why it's a problem |
|---|---|
| A rename or drop in the same PR as the code that depends on it | Old code breaks the moment the migration runs, or new code breaks until it does |
| `NOT NULL`, a unique constraint, or a foreign key added to a large table in one statement | Full-table check under a blocking lock |
| An index created without the concurrent or online option | Writes blocked for the length of the build |
| `UPDATE` with no `WHERE` batching on a large table | One huge transaction: locks, bloat, replication lag |
| A backfill inside the schema migration's transaction | Schema lock held for the whole backfill |
| A constraint added `NOT VALID` and validated in the same migration file | One transaction: the blocking lock from the first statement lasts through the validation scan |
| A down migration that drops data, described as safe | Rolling back destroys what was written since |
| An edit to a migration that has already been merged | Environments that ran the old version now disagree with the file |
| A new enum value written before every reader can handle it | Old readers crash or drop the record |
