# T097 result

## Commit

`d7080225` on branch `test/T097-tests-catch-second-device-script-breaks`,
cut from `d4d93c9b`. Committed by this session under the lead's brief (the
maintainer's permission, passed on).

```text
test(sync): run the second device's script in cargo test

The bridge measurement's device B was run only by the measurement,
against a live backend. A change to a reply its steps read kept every
gate green: F151 changed what SyncPass answers, and only a measurement
run found it.

The steps move into a file the example and a new binding test both
include. The test runs them against the engine's fake server, by note
id and by title, and checks that the typed text reaches device A.

Closes T097
```

## Summary

Device B's steps (enrol, open, find the note, type, sync) moved from
`examples/second_device.rs` into `examples/second_device/script.rs`.
`examples/second_device/main.rs` keeps what belongs to the process: the
runtime, the environment, the database file, `Session::new` and the
printed line. A new test, `bindings/flutter/tests/second_device.rs`,
includes `script.rs` and the engine's `fake_server.rs` by path, sets up
device A through its own session, runs the script as device B, then
syncs A and reads the note.

One change to the plan's shape: the script drives `super::Device`, a
type alias each includer declares, instead of being generic over the
HTTP and clock ports. A generic function has to name `Http`, which the
facade does not export; the example would have imported it from
`keepclone_sync`, reaching past the facade (`40-log.md`).

Where to look: `script.rs`'s module comment and `enrol_and_type`; the
test's `typed_by_b`.

## Acceptance Criteria

```yaml
AC1_a_reply_change_fails_cargo_test:
  met: yes
  evidence: >-
    F151's case as the mutation: synced() put back in its pre-80266138
    form (SyncPass sent through send(), expect("PassFinished", ..), and
    the PassFinished arm back in expect()). `cd core && cargo test -p
    keepclone-flutter --no-fail-fast`: both new tests FAILED at
    tests/second_device.rs:81 with `called Result::unwrap() on an Err
    value: "wanted PassFinished, and the core answered Accepted"` -- the
    message the measurement stopped with. The other 24 tests of the
    crate passed. Restored from a copy; `cmp` showed it identical.
  second_mutation: >-
    To show the landing claim can fail on its own (plan row 4): the
    Edit step removed from type_into, the pass still sent. Both tests
    FAILED at the body assertion (lines 43 and 51): left "milk", right
    "from the other device: milk". B's pass assertion, one line above,
    passed: a pass that pushes nothing does not satisfy the test.
AC2_by_id_and_by_title:
  met: yes
  evidence: >-
    tests/second_device.rs has two tests,
    device_b_types_into_a_note_named_by_id_and_device_a_receives_it
    (Note::Id) and ..._named_by_title_... (Note::Title(TITLE)); both
    ok in the full run. The by-title one goes through titled():
    OpenView, ViewCount, ViewWindow, CloseView. The second mutation
    above failed both, so both reach the script's end.
AC3_example_unchanged_for_its_callers:
  met: yes
  evidence:
    binary_path: >-
      `cd core && cargo build --release -p keepclone-flutter --lib
      --examples` wrote core/target/release/examples/second_device
      (see Tests), the path measure.dart:24 runs. No [[example]] table.
    environment_and_output: >-
      `grep -o 'KEEPCLONE_[A-Z_]*\|println!.*' | sort | uniq -c` over the
      base example (git show d4d93c9b:...second_device.rs) and over
      main.rs + script.rs: the same seven names with the same counts,
      and the one line `println!("device B typed and pushed:
      {pass:?}");`, with `pass` still a PassEnded.
    refusals: >-
      which_note, BOTH_NAMED, NONE_NAMED and named() are in main.rs
      unchanged; the variables are read in the same order as before,
      before the database is opened. titled()'s refusals are in
      script.rs unchanged.
    not_touched: mobile/tool/measure/ (git diff --stat names no file there)
AC4_toolbox_says_which_gate_runs_it:
  met: yes
  evidence: >-
    doc/toolbox.md, row `cd core && cargo build --release -p
    keepclone-flutter --lib --examples`: a paragraph headed "`cd core &&
    cargo test` runs its steps; it does not run the backend", naming
    script.rs, the test, both ways a note is named, and that a live
    server's answers are still shown only by the measurement and the
    by-hand steps.
AC5_core_gate_clean:
  met: yes
  evidence: see Tests
```

## Changes

```yaml
core/bindings/flutter/examples/second_device/main.rs: >-
  the process: runtime, environment, database, Session::new over the
  platform ports, the printed line; declares `type Device =
  Session<Keychain>` for the script
core/bindings/flutter/examples/second_device/script.rs: >-
  the steps (enrol_and_type, type_into, titled, live_notes,
  every_card, synced) and Keychain, over `super::Device`; git follows
  the old file here, since most of its lines are these
core/bindings/flutter/tests/second_device.rs: >-
  device A (CreateAccount, Enrol, Open, a note titled and written,
  SyncPass, RecoveryKit for B's credentials), then the script as B,
  then A's pass and its read of the note's first line
core/bindings/flutter/Cargo.toml: >-
  [dev-dependencies] keepclone-crypto, keepclone-sync, serde_json:
  what fake_server.rs imports; commented as the test's alone
core/Cargo.lock: the three names in keepclone-flutter's list
doc/toolbox.md: the example row's paragraph (AC4)
core/doc/slices/bindings-flutter/bindings-flutter.md: >-
  the layout block names examples/second_device/ with main.rs and
  script.rs, and tests/second_device.rs
```

## Tests

```yaml
cd core && cargo fmt --check: clean
cd core && cargo clippy --all-targets -- -D warnings: clean
cd core && cargo test --no-fail-fast: >-
  1896 passed, 0 failed, 61 ignored, over 107 test binaries; the two
  new tests ok
cd core && cargo build --release -p keepclone-flutter --lib --examples: >-
  finished; wrote core/target/release/examples/second_device and
  core/target/release/libkeepclone_flutter.so (both timestamped by
  this build)
the built binary, `env -i`: >-
  `Error: "KEEPCLONE_SERVER_URL names what this device needs"`, exit
  1: the refusal and exit code of the base, before any network
cairn arch check: no findings (the dev-dependencies add no edge)
not_run: >-
  no live, device or stack step (the plan has none); the measurement
  itself was not run
```

## Documentation

Updated: the toolbox row and the slice page, as above. Left alone: the
measurement row and `mobile/tool/measure/` (unchanged callers), and
`fake_server.rs` (included as it is).

## Steps the lead's brief took over

- The branch was cut from `d4d93c9b`, not from `main` by name.
- No `roady task start` or `roady task review`; the lead sets the
  status and commits the store.
- The commit in the worked repository was made by this session.

## Follow-up

None filed.

Noticed: the slice page's layout block did not list
`tests/storage_handle.rs` before this change, and still does not.
