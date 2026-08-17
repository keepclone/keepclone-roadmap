# Commit

```text
refactor(sync): name the sequence column for what it holds

nextSeq() increments accounts.next_seq and reads it back in the same
statement, so the value it returns is the sequence the row about to be
written will carry. After the first push the column reads 1 and sequence
1 already exists: it holds the highest allocated sequence, never the next
free one. maxSeq() reads the same column and its KDoc says exactly that
-- the column name was the only thing in the system that disagreed.

Renamed to last_seq, and the entity property with it: leaving Account
.nextSeq would relocate the lie rather than fix it. Both comments now
state the post-increment convention outright, since a corrected name
still does not explain why 0 means "nothing written yet".

V1__init.sql is edited in place. It is the only migration and there is no
deployed instance -- but an existing dev volume will refuse to start on a
Flyway checksum mismatch until `docker compose down -v`.

The method names are untouched. nextSeq() names an action and the action
is honest; maxSeq() returns what it says it returns.
```

# Summary

One column carried two meanings. `accounts.next_seq` was named as though it
pointed at the next free sequence, while the statement that maintains it —
`update accounts set next_seq = next_seq + 1 ... returning next_seq` — hands
its caller the post-increment value, which becomes the seq of the row being
written. So the column has always held the *highest allocated* sequence.
`ChangeLogStore.maxSeq` reads it and documents it correctly, under the
opposite name.

It is now `last_seq`, and `Account.nextSeq` is `Account.lastSeq`. The rename
stops at names that assert something false: `ChangeLogStore.nextSeq()` names
an action ("give me the next sequence") that is true, and `maxSeq()` returns
the highest allocated sequence, which is what its KDoc already claimed.
`20-prompt.md` left both to judgement.

# Changes

- **`backend/.../db/migration/V1__init.sql`** — `next_seq` -> `last_seq`, and
  the `account_key_material` comment that names it when arguing the hot-row
  access pattern. The column comment now also states that the value is read
  back post-increment and that 0 means nothing has been written yet — the
  fact the old name hid, and half of what the acceptance criteria ask for.
  **Edited in place**, see Follow-up.
- **`backend/.../account/Account.kt`** — property `nextSeq` -> `lastSeq`,
  `@Column(name = "last_seq")`, KDoc rewritten to lead with what the field
  holds rather than what it is for. The entity property is the column in
  another layer, and the root rule is one name per concept from database
  column to wire field.
- **`backend/.../sync/ChangeLogStore.kt`** — the two SQL statements, plus a
  KDoc paragraph on `nextSeq()` recording the post-increment convention at
  the one place that implements it. `maxSeq()`'s KDoc needed no edit; it now
  agrees with the column it reads.

# Tests

`./gradlew test` — **75 tests, 0 failures, 0 errors, 0 skipped**, counted
from `build/test-results/`. No test was added: this is a rename with no new
behaviour, and the existing suite already covers the allocator from both
sides — contiguous ranges, idempotent replays consuming no sequence, and the
sibling-device pull. Hibernate runs as `validate`, so any mismatch between
`@Column` and the migration would have failed every integration test at
context startup.

**Fresh container, the acceptance criterion the suite cannot cover.** Brought
the stack up on a genuinely empty volume via an isolated project
(`BACKEND_PORT=18080 docker compose -p keepclone-t010 up --build -d`) rather
than `docker compose down -v`, which would have destroyed the existing local
dev database for the sake of a test. Flyway logged *"Successfully validated 1
migration"* and *"Successfully applied 1 migration ... now at version v1"*,
the app reached `Started BackendApplicationKt`, `/actuator/health` returned
`UP`, and `\d accounts` shows `last_seq bigint not null default 0` with no
`next_seq`. Torn down with `-v` afterwards.

`python3 tool/smoke_test.py --base-url http://localhost:18080` against that
instance — **50/50 checks passed**. Worth the extra step here because the
smoke test is the only place the post-increment convention is asserted end to
end: *"a caught-up device's push starts exactly at its cursor -- cursor=1
first=2"* is exactly the behaviour the old column name denied.

# Documentation

- **`doc/adr/0020-key-management.md`** — one word. It names `Account`'s
  property when arguing why the wrapped keyring lives in its own table
  instead of riding along on the hottest write path; that argument is
  unchanged, only the field's name is. No Revisions entry: this reverses
  nothing and decides nothing. Re-read `doc/adr/README.md` to confirm no
  other ADR's reasoning rests on the name — ADR-0012 governs the log row and
  never mentions this column.
- **No architecture-doc change was needed**, which was checked rather than
  assumed. `doc/architecture.md` and `backend/doc/architecture.md` both
  describe "a counter column on `accounts`" without naming it, so the rename
  does not falsify either.

# Follow-up

- **An existing dev volume will refuse to start.** `V1__init.sql` was edited
  in place, against `backend/CLAUDE.md`'s rule that a merged migration is
  immutable. The task sanctioned it explicitly and the reasoning holds — one
  migration, no deployed instance, and `backend/doc/architecture.md` already
  records an earlier V1/V2 fold on the same argument — but the cost is real
  and lands on whoever pulls this: Flyway fails on a checksum mismatch until
  `docker compose down -v`. There is no data worth preserving in any current
  instance; this is a prototype with no release.
- **This is the last cheap moment for schema naming.** The same argument
  retires the day a real instance exists. Nothing else in the schema is known
  to be misnamed — this one was found by the architecture and drift review
  (C1), not by a sweep — but if another is suspected, it is cheaper to look
  now than after v1 ships.
