# Result — T024

## Commit

```text
feat(core): stop making every keystroke wait for the disk

SQLite ran on its compiled-in journal and sync level, which nothing
here chose: one committed transaction cost 14 ms on a file and 8-13 ms
on OPFS whatever it carried, and an editor operation is one
transaction. A write-ahead log at the normal sync level takes that
commit to tens of microseconds, at the price of the last seconds of
typing to a machine losing power — an app that is killed still loses
nothing. The pragma answers the mode in force rather than failing, so
the answer is read back and a database that will not take the log is
refused by name.

The engine also rebuilt the stored note from its bytes on every
operation, the one term that grew with the note. It now keeps the
decoded document of the record a shell holds open, keyed by the row it
came from, so a write by anybody else leaves a copy that is not used
and costs a decode rather than an edit.

Closes T024
```

## Summary

Two changes, both below the facade, no new message.

**A — the pragmas.** `Storage::open` asks for `journal_mode = WAL` and
`synchronous = NORMAL`, and on wasm `locking_mode = EXCLUSIVE` before
them. The journal-mode answer is read back, because the pragma reports
the mode in force rather than failing; anything but `wal` (or `memory`,
which is what an in-memory database answers and has nothing to lose) is
`StorageError::JournalModeRefused`, naming what it got.

**B — the kept document.** `merge_edit` takes the engine's decoded copy
of a record in `open_records` instead of rebuilding it from
`sync_records.document`, and leaves the document it wrote there for the
next keystroke. The copy carries the row bytes it was decoded from and
is used only while the row still matches them, so the seven other
writers of a record row need no invalidation call and cannot forget one.

## Changes

| File | What it now does |
| --- | --- |
| `core/crates/keepclone-storage/src/lib.rs` | `choose_the_journal` beside the `secure_delete` line; `JournalModeRefused`; a unit test module reading both pragmas off the connection `open` returns |
| `core/crates/keepclone-storage/tests/storage.rs` | a refused journal mode is a named error; a second `open` on a file held under exclusive locking fails loudly; a row written before a kill is read back from the log; temporary files take their `-wal` and `-shm` siblings with them |
| `core/crates/keepclone-core/src/storage.rs` | the facade maps the new variant onto its existing `Database(String)`, so no shell-facing enum grows a variant |
| `core/crates/keepclone-sync/src/engine.rs` | `KeptDocument`/`KeptDocuments`, `merge_edit`'s sixth argument, `decodes_while_open`, `close` forgets the copy |
| `core/crates/keepclone-sync/src/account_records.rs` | its three `merge_edit` calls pass no kept copy |
| `core/crates/keepclone-sync/tests/keystrokes.rs` *(new)* | 11 tests: the decode count, and one per writer of a record row |
| `core/crates/keepclone-sync/tests/editor_write_cost.rs` *(new)* | the `#[ignore]`d measurement, with the snapshot growth per typed character the plan added |
| `core/crates/keepclone-sync/tests/support/mod.rs`, `keepclone-core/tests/{support,live_support}/mod.rs`, `keepclone-core/tests/storage.rs` | the same `-wal`/`-shm` cleanup: a fresh database beside a foreign log is what loses rows |
| `core/bindings/wasm/check/worker.js`, `check.mjs` | a hundred timed committed writes on OPFS, reported; `SCHEMA_VERSION` 2 → 5 |
| `core/doc/architecture/storage.md` | *What a keystroke waits for*: the pragmas, the numbers, what a kill may take, and why the browser needs the third line |
| `core/doc/architecture/sync.md` | *An open record's document is kept decoded between keystrokes*, with the seven writers as its trap binds |
| `core/doc/architecture/bindings.md` | the check's verdict gains `writeTimed`, and `migratedTo` is 5 |
| `doc/adr/0016-snapshot-cadence-and-retention.md` | the 2026-09-21 revision: *no edit stays only in memory* stands, and what the commit now promises against |
| `doc/toolbox.md` | the row for the measurement, `--test-threads=1` and why |

Not touched, deliberately: `application/messages.rs` (`git diff 3e81883`
prints nothing for it), the Flutter binding, `mobile/`, `frontend/`,
`Sealer::seal_as`, `merge_edit`'s merge-not-replace, `secure_delete`,
the cadence, and the migration list (`LATEST_VERSION` stays 5).

## Tests

Rebased onto `be400e5` (F110) and re-gated there:

```yaml
cargo fmt --check:                                     clean
cargo clippy --all-targets -- -D warnings:             clean
cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm:  clean
cargo ndk -t x86_64 clippy -p keepclone-flutter:       clean
cargo test:                                            793 passed, 0 failed
cargo build -p keepclone-flutter:                      built
mobile/packages/keepclone_core && fvm flutter test:    19 passed
mobile && fvm flutter test:                            21 passed
mobile && fvm flutter test tool/measure (release, shared stack):  3 passed
wasm-pack build bindings/wasm --release --target web:  built
check.mjs --browser chromium:                          exit 0, passed: true
check.mjs --browser firefox:                           exit 0, passed: true
flutter_rust_bridge_codegen generate:                  0 files moved
```

**Through the bridge, on the real stack** (`core_bridge_test.dart`, 200
samples, release library): one keystroke **median 998 µs**, mean 1 014,
slowest 1 563 — against the 11–17 ms F110 measured with the same test.
The bridge's own round trip (`Command.phase`) is 152 µs of that.

The browser check passes outright for the first time: it was exiting 1
at `3e81883` on both browsers because it pinned `SCHEMA_VERSION = 2`
against a storage crate at 5 (veto row 7).

**What one editor operation costs** (median µs, release, i7-9750H,
ext4 on LVM, `--test-threads=1`):

| note | at `3e81883` | after |
| --- | --- | --- |
| 200 B | 14 326 | **282** |
| 5 KB | 15 226 | **271** |
| 100 KB | 18 521 | **294** |

A keystroke on a 100 KB note costs 1.04× one on a 200 B note, and both
are 2 % of a 16.7 ms frame. One 40-byte commit, same bench:
`delete + FULL` 10 119 µs against `WAL + NORMAL` 77 µs.

**In a browser worker on OPFS**, one committed write, median of a
hundred, taken with and without the pragmas on the same build:

| browser | before | after |
| --- | --- | --- |
| Chromium 153 | 7.6 ms (worst 11.3) | **0.075 ms** (worst 0.20) |
| Firefox 153 | 13.4 ms (worst 34.3) | **0.18 ms** (worst 1.88) |

So WAL does work over the OPFS pool VFS in exclusive-locking mode — the
one thing the plan could not pre-decide — and U010's 10–30 ms per
keystroke was the per-transaction wait and nothing else.

**What a typed character adds to the stored snapshot** (200 characters
drawn from all 95 printable ASCII, one write each, stamped at seven a
second): **2.67 B/character** typed in sequence at one caret,
**9.23 B/character** scattered across the note. Unchanged by this task —
it is the document encoding rather than the write — and above the ~1 B
the plan expected. See Follow-up.

**The load-bearing tests were proved able to fail.** With the kept
copy's row check removed, a pull's edit is lost (`the pulled edit is
gone: list bread eggs`) and a fork reset and a refetch both abort inside
Loro. A seal, a compaction, a rebuild and an account record's repair
stay green under that mutation for reasons `40-log.md` records — none of
them is a writer that meets a live session.

## Documentation

Written: the two architecture pages above, the ADR revision, the toolbox
row. `storage.md` also carries *the database is a pair of files now* —
what a kill leaves in the `-wal`, and that anything copying, deleting or
reusing a database path takes the log with it. Left alone deliberately: `doc/design-notes/2026-09-20-*` and
`U010`'s result, which are dated records of what was thought then and
quote the 0.33 ms in-memory figure as "native" — the living pages that
repeat it are the ones corrected. `application-api.md`'s "stored at
once; sealed by the next pass" is still true and unchanged.

## Follow-up

* **A scattered character costs about 9 bytes of stored snapshot.**
  Sequential typing costs 2.67, against the ~1 B/character the plan
  expected from Loro's run-length encoding. Every checkpoint of a note
  carries that weight to the server. A task of its own, as the plan
  says.
* **A second connection for reads, in WAL mode, natively.**
  `attachments.md` already names it as what would lift a forking pull's
  87 ms per picture off everything queued behind the one connection;
  WAL is now in force, which is the half that was missing.
* **`roady skills path … --roadmap <path>` is not a flag roady takes**
  (exit 2, `unrecognized arguments`), while `roady task path` accepts it
  and still exits 2. Recorded as friction.
* **One line under `mobile/` was left for F110's owner.**
  `mobile/packages/keepclone_core/test/crypto_vectors_test.dart`'s
  `_temporaryLocation` deletes the `.sqlite` and leaves `-wal`/`-shm`, so
  a run that fails before `close()` leaves a log that the next run with
  the same pid opens beside a fresh database. The four Rust helpers were
  fixed the same way; this one is out of this task's boundary.
* **A journal-mode refusal reaches a shell as `CoreStorageErrorKind.database`**
  with the mode in its message. Giving it a `kind` of its own means
  `api.rs` and both generated halves, which are serial — the lead's call,
  not taken here.
* The task's status could not be moved to `in-progress` in the store:
  both a `sed` and an editor write to `00-meta.yml` were refused by the
  permission system as a shared resource.
