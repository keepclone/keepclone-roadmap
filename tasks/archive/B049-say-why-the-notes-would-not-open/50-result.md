# B049 — result

## Commit

Committed by the executor under the lead's permission, on
`fix/B049-say-why-the-notes-would-not-open`, as `a9df9091`:

```text
fix(mobile): say why the notes would not open on this phone

A refused start showed one sentence whatever the cause, because the
client dropped the start's refusal and every command after it was
answered NotStarted. A newer build's database and a full phone also
reached the shell as CannotOpen, since Session::new's migrate refusal
skipped the storage mapping.

The binding now names SchemaAhead and DeviceFull, on both roads a
start takes. BridgeCoreClient keeps what start() threw and throws it
for every later command without dispatching. The start screen gives
those two and JournalModeRefused a sentence each; the rest keep the
old one, and none offers Try again.

Closes B049
```

Steps the lead's brief took over: the status changes (`roady task
start`, `roady task review`) and the store's commit are the lead's;
the commit in the worked repository was made here.

## Summary

- Core, Flutter binding only: `CoreUnavailableKind` gains `SchemaAhead`
  and `DeviceFull`. `storage_refused` maps them; a new
  `session_refused` sends `Session::new`'s `EnrolmentError::Storage(_)`
  through `storage_refused` and anything else to `CannotOpen`. `open`
  uses it. Bindings regenerated.
- Shell: `BridgeCoreClient` keeps what `start()` threw. Every command
  after it, in the lane or beside it, throws that value and never
  reaches `dispatch`. The stream still closes empty; the one WARNING
  stays.
- `StartStop` gains `schemaAhead`, `deviceFull`, `journalModeRefused`
  with the plan's sentences (rows 5-7), none with Try again. Every
  other `CoreUnavailable` stays `noCore`.

Where to look: `api.rs` `storage_refused`/`session_refused`,
`bridge_core_client.dart` `_keepTheRefusal`/`_dispatch`,
`start_screen.dart` `of`.

## Acceptance Criteria

```yaml
a command after a refused start fails with the start's refusal:
  evidence: core_client_test "a core that will not start ... throws
    the start's own refusal without reaching the bindings": a command
    sent before the refusal landed, one in the lane after it and one
    beside the lane each throw the start's SchemaAhead refusal;
    bindings.commandIds is empty.
  can fail: run against the base lib/ (patch set aside, tests kept),
    it fails (B049-two-files-on-base-lib.txt in the lead's scratchpad):
    base dispatches and answers notStarted.
three causes, three sentences; the rest unchanged; no Try again:
  evidence: phase_route_test "a core that is not there because of
    <kind> says its own sentence and offers nothing to press", six
    cases: schemaAhead, deviceFull, journalModeRefused each find their
    sentence; cannotOpen, stopped, notStarted find "keepclone could
    not open its notes on this phone."; all find no "Try again" and
    one start sent.
  can fail: the three new-kind cases fail against the base lib/.
  core side: actor.rs
    a_database_ahead_of_this_build_is_refused_by_its_own_kind (a real
    start over a file at user_version 999 is SchemaAhead, message
    names 999 and this build's version; base asserted CannotOpen
    here), a_device_with_no_room_is_refused_by_its_own_kind (both
    mapping roads), a_session_refusal_that_is_not_the_storage_is_still_cannot_open,
    and the unchanged a_file_that_cannot_be_created_is_still_cannot_open
    and journal-mode tests.
no sentence renders the message, a kind name or a schema version:
  evidence: phase_route_test "no refusal is rendered as the value it
    threw" now also drives every CoreUnavailableKind with a message
    carrying "the platform said this" and "999", and checks for
    neither, nor "CoreUnavailable", nor any kind's name.
  reading: every StartStop sentence is a const string.
the event stream carries no error; the test updated, not deleted:
  evidence: the same core_client_test, run under runZonedGuarded with
    a listener that has no onError: nothing unhandled, nothing seen,
    the stream closed; the refusal logged exactly once.
```

## Changes

```yaml
core/bindings/flutter/src/api.rs: the two kinds; storage_refused maps
  them; session_refused for Session::new's error
core/bindings/flutter/src/actor.rs: open maps through session_refused;
  the ahead test renamed and re-asserted; two new tests
core/bindings/flutter/src/frb_generated.rs: regenerated (three
  encoders gained two arms each)
mobile/packages/keepclone_core/lib/src/rust/api.dart: regenerated
  (the enum, the ignored-functions comment)
mobile/lib/core/bridge_core_client.dart: keeps the refusal and throws
  it for every later command
mobile/lib/core/core_client.dart, core_bindings.dart: comments
mobile/lib/start_screen.dart: three cases
mobile/test/core/core_client_test.dart: the refused-start test
mobile/test/phase_route_test.dart: six kind cases, the extended
  no-render test
core/doc/architecture/bindings.md: the kinds and what the shell does
  with the start's refusal
core/doc/architecture/storage.md: the two kinds from start
mobile/doc/slices/app/app.md: the refusal table
doc/toolbox.md: the log line and sentence a downgraded APK shows
```

## Tests

```yaml
cd core && cargo fmt --check: clean
cd core && cargo clippy --all-targets -- -D warnings: clean
cd core && cargo test --no-fail-fast: 1864 passed, 0 failed, 60
  ignored (base 1862)
cd core && cargo build -p keepclone-flutter: built
cd core && cargo ndk -t x86_64 clippy -p keepclone-flutter -- -D warnings: clean
flutter_rust_bridge_codegen generate: a second run changed 0 files
  (md5 of frb_generated.rs and lib/src/rust/ equal before and after);
  the bare-name check printed nothing
cd mobile && fvm dart format .: 0 changed
cd mobile && fvm flutter analyze: no issues
cd mobile && fvm flutter test: 2251 passed (base 2246)
cd mobile/packages/keepclone_core && fvm flutter test: 20 passed
cairn arch check: no findings
```

## Device check

Not run: the emulator was held by B227. For the maintainer, on a
phone or emulator (the toolbox's `cd mobile && fvm flutter build apk
--debug` row and its "It does not go back" paragraph):

1. Build and install an APK from a commit whose core migrates to a
   newer schema than this branch's, and open it once.
2. Run the `cargo ndk` row and build the debug APK on this branch;
   `install -r` it over.
3. Open keepclone. Expected: "The notes on this phone were saved by a
   newer version of keepclone. Install that version again to open
   them.", no button; Settings is out of reach, so read `logcat`: a
   `BridgeCoreClient` line `the core did not start: schemaAhead: the
   database is at schema version N, this build knows M` and a
   `PhaseRoute` line `a start was refused: CoreUnavailable(schemaAhead:
   …)`.
4. Install the newer APK again; the account is back.

Until a schema newer than this branch's exists on main, step 1 needs a
local commit that adds a migration.

## Documentation

Updated: the four docs under Changes. Left alone: `bindings.md`'s
sections that say a Rust `dispatch` over an empty slot answers
`NotStarted` — still true in Rust, and the actor is unchanged.

## Follow-up

None found. `B176` (the way off the device) can now branch on the
three kinds.

## Noticed by the review

- Row 10 (anything else start() throws is passed on unchanged) has no committed test; a temporary test showed the same object is thrown and no command reaches the bindings.
- `core/doc/architecture/bindings.md` near line 801 says DeviceFull is met "not by Storage::open"; any SQLite write can raise it. The code maps both paths.
