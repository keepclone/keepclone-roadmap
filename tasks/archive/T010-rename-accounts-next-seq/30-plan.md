# Analysis

Position 7 of 34 in the v1 execution order.

`nextSeq()` runs `update accounts set next_seq = next_seq + 1 ... returning
next_seq`, and the value it returns *is* the sequence the row about to be
written will carry. So after the first push the column reads 1 and sequence 1
already exists. It holds the highest allocated sequence, not the next free
one. `maxSeq()` reads the same column and its KDoc says exactly that -- the
column name is the only thing in the system that disagrees with the code.

A column rename gets more expensive with every deployed database. There is
still one migration file, edited in place -- do it now or accept the wrong
name permanently.

## What gets renamed, and what does not

Only names that assert something false change:

- **`accounts.next_seq` -> `accounts.last_seq`.** The lie.
- **`Account.nextSeq` -> `Account.lastSeq`.** The entity property *is* the
  column in another layer, and the root rule is that one concept keeps one
  name from database column to wire field. Leaving it would relocate the lie
  rather than fix it.
- **`ChangeLogStore.nextSeq()` keeps its name.** It names an action, not the
  column: the caller asks for the next sequence and gets it. That is true.
- **`ChangeLogStore.maxSeq()` keeps its name.** "The highest sequence
  allocated to this account" is what it returns and what its KDoc already
  says. B001 made it load-bearing in `pull`; renaming it buys nothing and
  moves a call site that has just been reasoned about.

`20-prompt.md` explicitly leaves the method names to judgement -- "the column
is what is being corrected" -- so this follows the task rather than widening
it.

## Editing V1 in place

`backend/CLAUDE.md` says migrations are immutable once merged. This task
overrides that deliberately and for a stated reason: there is one migration,
no deployed instance, and `backend/doc/architecture.md` already records that
an earlier V1/V2 split was folded together on the same argument. The cost is
real and local -- an existing dev container refuses to start with a Flyway
checksum mismatch until `docker compose down -v` -- and it is paid once,
now, instead of by every future reader of a wrong column name.

# Implementation Strategy

Mechanical rename, then prove the schema still builds from scratch. There is
no data migration to reason about because there is no data to preserve.

The column comment in `V1__init.sql` currently opens "This account's sequence
allocator", which describes what the column is *for* but not what it *holds*.
With the name corrected, the comment should also say the value is read back
post-increment -- that is the fact the old name hid.

# Files to Modify

| File | Change |
|---|---|
| `backend/src/main/resources/db/migration/V1__init.sql` | column definition (l.29) and the `account_key_material` comment that names it (l.56); extend the column comment to state the post-increment convention |
| `backend/src/main/kotlin/com/keepclone/backend/account/Account.kt` | property `nextSeq` -> `lastSeq`, `@Column(name = "last_seq")`, KDoc |
| `backend/src/main/kotlin/com/keepclone/backend/sync/ChangeLogStore.kt` | the SQL in `nextSeq()` (l.62) and `maxSeq()` (l.169) |
| `doc/adr/0020-key-management.md` | l.148 names `Account`'s property as `nextSeq` when arguing the hot-row access pattern |

Checked and needing no change: `SyncService` (calls the methods, not the
column), all tests, `tool/smoke_test.py`, `doc/architecture.md` and
`backend/doc/architecture.md` (both describe "a counter column on `accounts`"
without naming it), and the frontend (`_nextSeq` in the mock transport is an
unrelated local).

# Task Checklist

- [x] Rename the column in `V1__init.sql` and correct both comments there.
- [x] Rename `Account.nextSeq` to `lastSeq` and remap `@Column`.
- [x] Update the two SQL statements in `ChangeLogStore`.
- [x] Update ADR-0020's reference to the property.
- [x] Grep for surviving references.
- [x] `./gradlew test`.
- [x] Bring a container up on a fresh volume to prove Flyway is happy.

# Risks

- **A stale dev volume.** Anyone with an existing database hits a Flyway
  checksum mismatch on the next start and must `docker compose down -v`.
  Unavoidable given the approach; it belongs in `50-result.md` where whoever
  pulls the change will find it.
- **Hibernate is `validate`.** A missed rename between `@Column` and the
  migration fails at startup rather than at runtime, which is the good
  failure -- the integration tests will catch it.
- **A missed string reference.** The column name appears only inside SQL
  string literals, which the compiler cannot check. The grep step is what
  covers it.
