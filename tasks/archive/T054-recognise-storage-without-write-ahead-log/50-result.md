# Result

Branch `fix/T054-recognise-storage-without-write-ahead-log`, tip
`d2f62a40`, rebased onto `fee5867e` without conflict (first cut
from `9436ff80` as `fc74e6a2`).

Under a lead: the lead set `in-progress`, runs `roady task review` and
commits the store. The lead gave permission to commit in the worked
repository; this branch carries the commit below.

## Commit

```text
fix(core): let the app tell storage without a write-ahead log apart

Storage that cannot carry the write-ahead log reached the app as
CannotOpen, the same kind as any other failure to open. Clearing the
app's data cures a damaged file but not such storage, so the start
screen's next tasks (B049, B176) need to tell the two apart by kind,
not by reading a message.

The facade's StorageError keeps JournalModeRefused { granted } instead
of folding it into Database. The Flutter binding gives it its own kind
on CoreUnavailable (what start throws) and on CoreStorageError (the
CoreStorage handle); the kept mode stays in message. Every other
failure to open keeps its kind. No words on screen change.

Closes T054
```

## Summary

The refusal already had a name in the storage crate. The facade folded
it into `Database(text)`, and `actor::open` turned every open failure
into `CannotOpen`. Now the name survives both: `start` throws
`CoreUnavailable { kind: JournalModeRefused, message }`, and
`CoreStorage.open` throws `CoreStorageError { kind:
JournalModeRefused, message }`. The message still names the mode
SQLite kept (`... it is on delete`). Where to look: the facade's
`From` in `storage.rs`, `CoreUnavailable::storage_refused` in
`api.rs`, and its one caller in `actor::open`.

## Acceptance Criteria

| Criterion | Evidence |
| --- | --- |
| `start` over a database without the log refuses with `JournalModeRefused`, not `CannotOpen`; message names the mode | `actor::tests::a_start_over_storage_without_the_log_is_refused_by_its_own_kind` passes: kind `JournalModeRefused`, message contains `delete`, and the next `dispatch` answers `NotStarted` (slot empty). With the base's fold restored it failed: `left: CannotOpen, right: JournalModeRefused` |
| The `CoreStorage` handle's `open` refuses with the same kind | `tests/storage_handle.rs`, `the_handle_refuses_storage_without_the_log_by_its_own_kind`, passes; with the fold restored it failed `left: Database`. The package's Dart test `storage that cannot keep the log is refused by its own kind` passes over the built library (20 of 20) |
| The facade's `StorageError` carries its own variant with the mode; `storage.rs` no longer folds it | `keepclone-core/tests/storage.rs`, `a_database_that_will_not_take_the_log_is_refused_by_its_own_name`, asserts `JournalModeRefused { granted: "delete" }`; it panicked at `tests/storage.rs:46` with the fold restored. The fold and its comment are gone from the diff |
| Every other failure to open arrives as today | `a_file_that_cannot_be_created_is_still_cannot_open` (Storage::open's other errors, through the new mapping) passes, and failed when the mapping was widened to answer `JournalModeRefused` for every cause. `a_database_ahead_of_this_build_is_still_cannot_open` (Session::new's path) passes with `999` in the message; that path is unchanged code, so this one is a guard that also passes on the base. The handle's existing `Closed` test passes |
| The start screen shows the same sentence | `git diff fee5867e -- mobile/lib mobile/test` is empty; `fvm flutter test` in `mobile`: all 2139 pass (the tests D015 and D031 added among them) |
| `storage.md` and `bindings.md` say how the refusal reaches a shell | `storage.md`, after "The answer is read back, and a refusal is an error": the paragraph on the kind at each layer and on no fallback. `bindings.md`, "`start()` answers a `Future` of its `Stream`...": the kind is `CannotOpen` except `JournalModeRefused` |
| Core checks, the regeneration check and the mobile checks are clean | See Tests |

## Changes

```yaml
core/crates/keepclone-core/src/storage.rs:
  StorageError::JournalModeRefused { granted }, mapped one to one from
  the storage crate's variant
core/crates/keepclone-core/tests/storage.rs:
  the facade answers the refusal by name, with "delete"
core/bindings/flutter/src/api.rs:
  JournalModeRefused on CoreUnavailableKind and CoreStorageErrorKind;
  CoreUnavailable::storage_refused (pub(crate), not generated); the
  handle's From maps the facade variant to the new kind
core/bindings/flutter/src/actor.rs:
  open maps Storage::open's error through storage_refused; Session::new
  and the runtime keep cannot_open. Three tests and Database::ahead()
core/bindings/flutter/tests/storage_handle.rs:
  new; the handle's open refuses by the new kind
core/bindings/flutter/src/frb_generated.rs,
mobile/packages/keepclone_core/lib/src/rust/api.dart:
  regenerated: variant 3 on both kind enums, and storage_refused in the
  generator's ignored-functions comment
mobile/packages/keepclone_core/test/crypto_vectors_test.dart:
  the handle's refusal through the bridge, by the Dart enum
core/doc/architecture/storage.md, core/doc/architecture/bindings.md:
  how the refusal reaches a shell
```

Untouched, as the Boundaries say: `keepclone-storage`,
`application/messages.rs`, `Failure`, the wasm binding, `mobile/lib`,
`mobile/test`.

## Tests

```yaml
cd core && cargo fmt --check:                     clean
cd core && cargo clippy --all-targets -- -D warnings: clean
cd core && cargo test --no-fail-fast:             1777 passed, 0 failed,
                                                  58 ignored (37 need a
                                                  backend, 21 are
                                                  measurements)
regeneration, twice, md5 over the 9 generated files: identical
collision check (perl line):                      printed nothing
cd core && cargo build -p keepclone-flutter:      clean
mobile/packages/keepclone_core fvm flutter test:  20 passed
mobile/packages/keepclone_core fvm flutter analyze: no issues
mobile/packages/keepclone_core fvm dart format .: only the new test,
                                                  reflowed
cd mobile && fvm flutter analyze:                 no issues
cd mobile && fvm flutter test:                    2139 passed
cairn arch check:                                 no findings
```

Nothing was run on a device. `mobile/.fvmrc` was left as committed by
both generator runs.

## Documentation

Updated `core/doc/architecture/storage.md` and `bindings.md` as
above. Left alone: `mobile/lib/core/bridge_core_client.dart`'s WARNING
line already prints `kind.name`, so it names the new kind with no
change; the screen's words are B049's.

## Follow-up

None new. B049 carries the kind to the screen (sentence proposed in
`30-plan.md`); B176 must not offer "clear this device" for
`JournalModeRefused`.

## Noticed

- `core/doc/architecture/bindings.md:710` leaves "The stream exists" alone on a short line after the insert (reviewer's nit, not changed after the review).
- `core/doc/architecture/storage.md:174-175` says the rollback journal costs "every keystroke about a hundredfold"; the page's own table gives about 130x per commit and about 50x per editor operation (reviewer's nit).
- A read-only file or directory holding an existing database opens and migrates; that failure surfaces at the first write, not at start; the description's claim holds only for a new file (reviewer's observation, outside the task).
