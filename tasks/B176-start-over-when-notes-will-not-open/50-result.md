# Result — B176

Tip: `d725b9ed` on `fix/B176-start-over-when-notes-will-not-open`,
rebased onto `d1cc4349` (first cut from `c47e20b6`, tip `09c07164`); the
slot is left detached there. Rebase: no file conflicted.
`doc/recovery.md` was reconciled with B163's restore text by hand: the
start over section names what a restore can cost and its sign-out.
`doc/security.md` needed nothing. Under a lead, which
took over these steps: it set `in-progress` and runs `roady task
review`; the commits were made on the branch under its permission; the
device walk was not required (row 17's host test is the evidence), and
its steps are below for the maintainer.

## Commit

Committed, two commits:

```text
c49c5b51 doc(adr): keep the server's address beside the keys, for a
         start over
d725b9ed fix(auth): let a phone whose notes will not open start over,
         signed in                                   (Closes B176)
```

## Summary

```yaml
core:
  keepclone-storage: Storage::remove (native): the database and its
    -wal, -shm, -journal, side files first; a missing file is no error
  keepclone-core: SERVER_BASE_URL_ENTRY; bind writes it before the
    token, sign_out removes it after the token; start_over(location,
    secrets) reads the keyring and the entry first, removes, then binds
    a new database (address, then settings id). No new Command, Phase,
    NoAccountCause or Failure; session.rs and messages.rs untouched
  binding: start_over(path, read, write, remove) -> CoreStartOverError
    {CoreRunning, Keystore, Database}; holds the slot's guard for the
    whole call, runs the facade on a short-lived thread; regenerated
shell:
  CoreBindings.startOver; BridgeCoreClient.startingOver
  StartStop: offersStartOver on noCore, and startOverFailed
  KeepcloneApp holds the client and swaps it; PhaseRoute is keyed by it
  and takes onStartOver; the question is confirmStartOver over
  confirmStep (a new app -> shared edge)
where to look first: core/crates/keepclone-core/src/enrolment.rs
  (start_over), core/bindings/flutter/src/actor.rs (start_over_in),
  mobile/lib/main.dart (_startOver, _KeepcloneAppState)
```

## Acceptance Criteria

Every check below was run on the tip, and each new one was made to fail
by a mutation of the change (listed under Tests) or fails on the base
because what it calls is not there.

```yaml
1 offers Start over on the shared "could not open" sentence only:
  green. phase_route_test "a core that is not there because of <kind>":
  cannotOpen, stopped, notStarted offer Start over; schemaAhead,
  deviceFull, journalModeRefused offer nothing; "a stop that offers Try
  again does not offer Start over" covers the keystore stops and the
  defect. On the base the three noCore rows draw no button. Mutation M6
  (noCore offersStartOver false) fails 15 tests
2 asks first, says what goes and comes back; Cancel removes nothing:
  green. "asks first, saying what goes and that the person stays signed
  in" reads row 12's title, message and button; "left by Cancel / a tap
  outside it / the back gesture, removes nothing" count zero start-over
  calls. Mutation M7 (no question) fails all 12 tests of the group
3 confirmed: only the database files go, the account is bound again and
  the notes download, with nothing typed and no reopen:
  green.
  - storage.rs "removing_a_database_removes_it_and_every_side_file_present"
    (database, -wal, -shm, -journal), "a_database_opened_where_one_was_
    removed_is_empty"
  - start_over.rs "the_account_comes_back_from_the_server_with_nothing_
    typed": a synced note, the file overwritten, start over, Start ->
    Enrolled, Open -> Opened, the note listed again;
    "every_secret_store_entry_stays_as_it_was": keyring, token, address
    and a shell entry (shell.theme_mode) unchanged, values included
  - phase_route_test "confirmed, starts over once and draws the phase the
    new core's start settles" (the root swaps the client, the opening
    screen shows), "keeps the theme mode chosen before it"
  - tool/measure/start_over_test.dart over the real library: a start
    refused CannotOpen over a broken file, startingOver, then Enrolled;
    entries unchanged; the broken bytes gone. Mutation M9 (bind nothing)
    makes it answer noAccount
  - the log file on the phone is not touched by any code path here
    (Storage::remove names the database path only)
4 the address kept outside the database from enrolment on, removed at
  sign-out; encryption.md and security.md say so:
  green. enrolment.rs "an_enrolment_keeps_the_servers_address_in_the_
  secret_store_too", "the_servers_address_is_kept_before_the_token_is_
  written" (mutation M2, no write: both fail, and 6 start_over tests);
  "a_sign_out_leaves_nothing_a_later_launch_could_unlock" (mutation M1,
  no removal: fails); the six session.rs drop tests now assert the
  keyring and the address stay. doc/encryption.md (enrolment step 5, a
  paragraph after the separate entries), doc/security.md (a paragraph
  after the keychain one)
5 a token the server no longer honours ends as today:
  green. start_over.rs "a_token_the_server_refuses_signs_the_device_out_
  at_the_open": Opened { SignedOut }, phase NoAccount { SignedOut };
  "a_device_the_server_had_dropped_is_told_so_again": no token before ->
  NoAccount { SignedOut }
6 a failed removal is said on the screen and in the log, can be tried
  again, renders no thrown value:
  green. phase_route_test "a removal that fails says so, offers Start
  over again and renders nothing it threw" (no message, no type name, no
  kind name), "a removal that fails is logged once, as a warning",
  "after a removal that failed, Start over runs again"; start_over.rs
  "a_start_over_run_twice_is_a_start_over"
7 no command to a session; nothing removed while a started core holds
  the database:
  green. phase_route_test "sends no command on the client that has no
  core"; actor.rs "a_start_over_while_a_core_runs_is_refused_and_removes_
  nothing", "no_start_spawns_while_a_start_over_holds_the_slot" (mutation
  M4, no live check and guard dropped early: both fail); the host test's
  second startOver over the live core throws CoreRunning and the core
  still answers; start_over.rs "a_secret_store_that_will_not_answer_
  removes_nothing" (mutation M3, remove before reading: fails)
```

## For the maintainer to read

**The revision on ADR-0008** (`doc/adr/0008-auth-token-in-secure-storage.md`,
in its own `doc(adr)` commit), drafted by the lead's decision under
RFC020's accepted answer (b names the kept address). It adds:

```yaml
revision 2026-10-18: the server's address joins the token and the
  keyring as a copy of the database's row, kept so a start over binds a
  new database with nothing typed; written before the token, removed at
  sign-out, kept by the server's drop
rationale r3 (logical): what has to outlive the database is kept beside
  the keys that outlive it; the address authorizes nothing, so it is a
  copy, not a move
alternatives: the address typed again on a start over; the address in
  the keychain only, the database row dropped
```

`cairn adr check`: no findings. No preference claim was added, so the
record's agent authority is unchanged (re-derive and propose).

## Device check

Not run; the lead did not require it. Steps for the maintainer, on an
emulator or a phone:

```sh
cd core && cargo ndk -t arm64-v8a -t x86_64 \
    -o ../mobile/android/app/src/main/jniLibs \
    build --release -p keepclone-flutter
cd mobile && fvm flutter build apk --debug
```

1. Install, connect to the stack, write a note, let it sync (the sync
   screen says synced).
2. Write a second note in airplane mode, so it does not reach the server.
3. Stop the app (`adb shell am force-stop dev.keepclone.keepclone`).
   Overwrite the database, which is in the app's support directory, and
   remove its log:
   `adb shell run-as dev.keepclone.keepclone sh -c 'echo broken > files/keepclone.sqlite; rm -f files/keepclone.sqlite-wal files/keepclone.sqlite-shm'`
4. Open the app: "keepclone could not open its notes on this phone."
   and a Start over button. No Try again.
5. Tap Start over: the question "Start over?" with the three sentences.
   Cancel: nothing changes. Tap again, "Start over and delete".
6. "Starting…", then "Opening your account…", then the list with the
   first note and not the second. Nothing was typed.
7. The theme chosen before is still the theme. Settings → the log on
   the phone shows "the person started over on this phone" at INFO,
   after "a start was refused: CoreUnavailable(cannotOpen: …)".
8. Settings → Devices: this device is marked as this one and cannot be
   removed.

## Changes

```yaml
core/crates/keepclone-storage/src/native.rs, lib.rs: Storage::remove
  (native), side files first; StorageError::FileSystem
core/crates/keepclone-storage/tests/storage.rs: four removal tests
core/crates/keepclone-core/src/ports.rs: SERVER_BASE_URL_ENTRY and why
core/crates/keepclone-core/src/enrolment.rs: bind writes the entry
  before the token; sign_out removes it; start_over, kept_binding,
  StartOverError (native)
core/crates/keepclone-core/src/storage.rs: Storage::remove (crate);
  FileSystem mapped to Database; the stranding comment names start_over
core/crates/keepclone-core/src/lib.rs: exports
core/crates/keepclone-core/src/account/devices.rs,
  application/devices.rs: comments on the missing device id
core/crates/keepclone-core/tests/start_over.rs: new, 9 tests
core/crates/keepclone-core/tests/enrolment.rs: 2 tests
core/crates/keepclone-core/tests/session.rs: the drop's entry set
core/bindings/flutter/src/api.rs: start_over, CoreStartOverError
core/bindings/flutter/src/actor.rs: start_over_in under the slot's
  guard, the facade on its own thread; 4 tests, FakeStore gains a held
  variant and an account's entries
core/bindings/flutter/src/frb_generated.rs,
mobile/packages/keepclone_core/lib/src/rust/**: regenerated
mobile/lib/core/core_bindings.dart: startOver on the seam and the
  generated class
mobile/lib/core/bridge_core_client.dart: startingOver
mobile/lib/core/secure_store_adapter.dart: doc comment, three entries
mobile/lib/start_screen.dart: offersStartOver, startOverFailed, the
  button, confirmStartOver
mobile/lib/main.dart: KeepcloneApp stateful, holds and swaps the
  client; PhaseRoute keyed by it, onStartOver, _startOver, the two log
  lines; main's startOver function
mobile/test/phase_route_test.dart: the noCore rows, 13 tests
mobile/test/core/core_client_test.dart: 2 tests; both fakes gain
  startOver
mobile/test/theme_mode_test.dart, auth/no_secret_is_rendered_test.dart:
  the new parameters
mobile/tool/measure/start_over_test.dart: new, row 17
mobile/doc/slices/app/meta.yml: app -> shared via confirm_step.dart
```

## Tests

Outputs are in the lead's scratchpad, `B176-*.txt`. The rerun after the
rebase onto `d1cc4349` is `B176-r2-*.txt`, all green:

- regeneration twice: identical, nothing changed, the bare-name check
  silent
- `cargo fmt --check` and clippy: clean
- `cargo test`: 1986 passed, 0 failed, 63 ignored, 111 binaries
- the wasm build, wasm clippy and `cargo ndk` clippy: clean
- package: 25 passed, analyze clean
- mobile: analyze clean, `fvm flutter test` 2333 passed
- `tool/measure/start_over_test.dart`: 1 passed
- `cairn arch check` and `cairn adr check`: no findings

The figures below are from the first run, on `c47e20b6`.

```yaml
cd core && cargo fmt --check:                       clean
cd core && cargo clippy --all-targets -- -D warnings: clean
cd core && cargo test --no-fail-fast:
  1973 passed, 0 failed, 62 ignored, 109 binaries
  (base c47e20b6: 1954 passed, 0 failed, 62 ignored, 108 binaries;
  +19 new: storage 4, enrolment 2, start_over 9, actor 4)
cd core && cargo build --target wasm32-unknown-unknown -p keepclone-wasm: ok
cd core && cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm -- -D warnings: clean
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate:
  run twice; md5 of frb_generated.rs and lib/src/rust/** identical
  after the second run; mobile/.fvmrc untouched
bare-name check (perl over the generator's output): prints nothing;
  4 "randomly pick one" lines, the four known same-item names
cd core && cargo build -p keepclone-flutter:         ok
cd core && cargo ndk -t x86_64 clippy -p keepclone-flutter -- -D warnings: clean
cd mobile/packages/keepclone_core && fvm flutter test: 25 passed
cd mobile/packages/keepclone_core && fvm flutter analyze: no issues
cd mobile && fvm dart format .:                      formatted
cd mobile && fvm flutter analyze:                    no issues
cd mobile && fvm flutter test:                       2333 passed
  (15 new: phase_route_test 13, core_client_test 2)
cd mobile && fvm flutter test tool/measure/start_over_test.dart: 1 passed
cairn arch check (slot):                             no findings
cairn adr check (slot):                              no findings
mutations, each reverted and the tests re-run green:
  M1 sign_out keeps the entry:           enrolment a_sign_out_leaves_... fails
  M2 bind writes no entry:               2 enrolment + 6 start_over fail
  M3 start_over removes before reading:  a_secret_store_that_will_not_
                                         answer_removes_nothing fails
  M4 no live check, guard dropped early: the two actor guard tests fail
  M5 database removed before its log:    a_side_file_that_cannot_be_
                                         removed_... fails
  M6 noCore offers no Start over:        15 phase_route tests fail
  M7 no question before start over:      12 tests of the group fail
  M8 app -> shared edge misnamed:        cairn arch check: 3 findings
  M9 start_over binds nothing:           the host test answers noAccount
not run: the device walk (not required; steps above), the backend
  checks (nothing here reaches the server's code)
```

## Documentation

```yaml
doc/adr/0008: the revision, in its own commit (above)
doc/recovery.md: "keepclone could not open its notes on this phone" —
  what Start over does, keeps and costs, and the three messages it is not
doc/encryption.md, doc/security.md: the third keychain entry
doc/toolbox.md: the measure row names start_over_test.dart
core/doc/architecture/account.md: the things a device holds (the
  heading drops "four"); a section "A start over replaces the database
  and keeps every entry" with a trap block; sign-out clears the entry
core/doc/architecture.md: the account page's index line
core/doc/architecture/bindings.md: "start_over() holds the slot, and
  waits on Dart from a thread of its own", with a trap block
core/doc/architecture/storage.md: "Removing a database removes the files
  beside it, the log first", with a trap block
core/doc/slices/bindings-flutter/bindings-flutter.md: the file table
mobile/doc/slices/app/app.md: the refusal table; "Notes that will not
  open are started over, in the same process"
mobile/doc/slices/app/meta.yml: the app -> shared edge with its why
mobile/doc/slices/core/core.md: startingOver beside starting, not a
  member and not a command
left alone: application-api.md (no command, phase or failure changed);
  doc/architecture.md (the sync model is unchanged)
```

## Follow-up

None filed.

Noticed:

- The shared `TemporaryDatabase` guard cleans `-wal` and `-shm` but not
  `-journal`; the new storage test writes one and `Storage::remove`
  takes it, so nothing is left. T105 owns that file.
- `fvm flutter test tool/measure` with no backend runs
  `core_bridge_test.dart` too, which needs one; the toolbox calls the
  plain line "the version only". Unchanged here.
