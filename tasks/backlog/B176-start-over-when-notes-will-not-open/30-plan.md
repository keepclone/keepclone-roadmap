# B176 — plan

**Written for RFC020 option a; the maintainer accepted option b on
2026-10-17 (keys kept, database removed, account bound again).** Rows
2, 4, 6 and 11 and the ending of row 7 no longer apply, and the
strategy, files, checklist, boundaries and done gate below were
written for the removal of the keys. Rows 1, 3, 5, 8, 9, 10, 12, 13
and 14 stand. `task-prepare` rewrites the plan for b; the RFC's
engineering review lists b's work and its estimate. The description's
"Decided in preparation" carries what b settles.

## Open to veto

Defaults taken in preparation, under a lead. Each row: what was
chosen, the alternative rejected, and why. Rows 1 and 2 carry the
signal reported to the lead; the rest have none.

```yaml
1_a_button_not_a_pointer:
  chosen: a Start over button on the start screen, behind one question
  rejected: the sentence names Android's Settings → Apps → keepclone →
    Storage → Clear storage, and nothing is built
  why: Clear storage costs the same and warns about nothing; the
    milestone wants a stuck state the person can act on, and a pointer
    into another app's settings leaves them to find it alone
2_remove_not_set_aside:
  chosen: the database and its side files are deleted, and both
    keystore entries removed, as sign-out removes them
  rejected: (a) rename the file aside and keep it; (b) remove the
    database and keep the two keys
  why: (a) nothing in the app could read the kept file back, it would
    hold the account's notes on the phone with nothing to open them,
    and it is a second thing; (b) an empty database settles NoAccount
    whatever the keystore holds (session.rs phase_holding), so kept
    keys give the person nothing without new core work, and leave key
    material behind that no screen can reach
3_which_refusals_offer_it:
  chosen: noCore only - CannotOpen, Stopped, NotStarted, the shared
    "could not open" sentence
  rejected: also schemaAhead, deviceFull, journalModeRefused
  why: installing the newer version opens a newer file with nothing
    lost; freeing space cures a full phone with nothing lost; storage
    without the log refuses an empty file the same (T054). The keystore
    cases and "other" keep Try again
4_the_core_removes:
  chosen: a binding function start_over removes the two keystore
    entries and the database files, through the facade and the storage
    crate; the shell calls it
  rejected: the shell deletes the files with dart:io and removes
    'keyring' and 'device_token' through ShellSecureStore
  why: which entries the core keeps and which files SQLite writes in
    WAL mode are the same on every platform (P001 r3); the facade
    already refuses to let a shell empty the database while the keys
    stay (storage.rs:40-49). Cost: the binding is regenerated
5_refused_while_a_core_runs:
  chosen: start_over holds the actor slot's guard for the whole call
    and refuses, removing nothing, when the slot holds a live actor
  rejected: trust the shell to call it only after a refused start
  why: deleting a database a session holds open is the one way this
    function could corrupt a working account; the guard also stops a
    start from spawning while the files go
6_keys_then_files:
  chosen: keyring, then device_token, then the database files; an
    entry or file that is not there is not an error
  rejected: files first
  why: sign_out's order. A failure part-way leaves a state the next
    start over finishes; files first would leave an empty database
    beside the old keys if the keystore then refused
7_restart_in_the_running_app:
  chosen: after the removal the root builds a new BridgeCoreClient and
    draws a new route over it; the person lands on the connect screen
  rejected: end on "Close keepclone and open it again"
  why: a refused spawn leaves the slot empty (actor.rs:226-242), so a
    second start in the process spawns over an empty file; and Android
    may resume the same activity, so main() would not run again and
    the person would stay on a dead screen (B049's row 6 risk)
8_what_stays:
  chosen: shell.theme_mode, shell.log_level and app_log.jsonl stay
  rejected: remove everything, as Clear storage does
  why: sign-out keeps the device's preferences; the log is how a
    helper reads why the notes would not open
9_screen_sentence:
  chosen: noCore keeps "keepclone could not open its notes on this
    phone." and gains the Start over button under it
  rejected: a second sentence naming the cost on the screen
  why: the cost belongs in the question, read at the moment of the
    choice; a sentence on the screen and the question would say it
    twice
10_button:
  chosen: "Start over", a FilledButton where Try again sits for other
    refusals
  rejected: "Reset", "Clear this device", "Remove notes"
  why: says what the person gets, not what is destroyed; the question
    says what is destroyed
11_question:
  chosen:
    title: "Start over?"
    message: |-
      Every note on this device is removed, with the keys that open
      them. Notes that reached the server stay there and come back
      when you connect again.

      Changes that have not reached the server yet are lost.

      Connecting again needs your recovery kit, or a device that is
      still signed in. Without either, your notes cannot be recovered.
    action: "Start over and delete"
    cancel: "Cancel" (confirmStep's own)
  rejected: the sign-out question word for word
  why: built on confirmSignOut's first two paragraphs and its
    "<verb> and delete" button; its third paragraph (the device row,
    syncing) does not apply to a phone that never opened. The last
    paragraph is doc/recovery.md's "Without the kit, your notes are
    gone". It matters more here than at sign-out: an open account
    can show the kit before it signs out, and this phone cannot
12_while_it_runs:
  chosen: the start screen's existing spinner and "Starting…"
  rejected: a sentence of its own ("Removing…")
  why: nothing new on the screen; a removal is milliseconds and the
    start that follows is what the spinner already says
13_failure_sentence:
  chosen: "keepclone could not remove the notes on this phone." with
    the Start over button under it again
  rejected: Try again; or the screen's noCore sentence unchanged
  why: a removal is safe to repeat (row 6), and the button already
    does that; the noCore sentence alone would hide that the removal
    failed
14_log_lines:
  chosen: INFO "the person started over on this phone" once the
    removal succeeded; WARNING "starting over failed: <kind>:
    <message>" on a failure, both under PhaseRoute
  rejected: no line
  why: a helper reading the shared log needs to know the database was
    replaced; no path, entry value or note text is in either
```

Sentences on the start screen and not changed here: "Starting…",
"The phone's keystore is slow to answer. Still trying…", the two
keystore sentences, "keepclone did not start. Try again.", B049's
three, "keepclone could not open its notes on this phone.", "Try
again".

## Lines with the neighbours

```yaml
B049: lands first (a dependency). It gives the kinds and sentences
  this task chooses among, and keeps the start's refusal in the
  client. It regenerates the binding too.
B177: executing now, lands first. A few lines in main.dart's _attempt;
  this task does not edit _attempt.
```

| file | B049 | B177 | B176 |
|---|---|---|---|
| `core/bindings/flutter/src/api.rs` | two kinds | — | start_over, its error |
| `core/bindings/flutter/src/actor.rs` | open's mapping | — | start_over_in |
| generated halves (both) | regenerated | — | regenerated |
| `mobile/lib/core/core_bindings.dart` | comment | — | startOver |
| `mobile/lib/core/bridge_core_client.dart` | kept refusal | — | startingOver |
| `mobile/lib/start_screen.dart` | sentences | — | button, question |
| `mobile/lib/main.dart` | — | `_attempt` | root swap, route action |
| `mobile/test/phase_route_test.dart` | tests | tests | tests, signature |
| `mobile/test/core/core_client_test.dart` | refused start | — | fake, tests |
| `mobile/doc/slices/app/app.md` | refusal table | likely not | table, section |
| `core/doc/architecture/bindings.md` | kinds | — | start_over |

## Analysis

```yaml
the screen today (after B049):
  _attempt catches the start's refusal, StartStop.of maps it; noCore
  draws its sentence and no button (start_screen.dart:137-162)
the client after a refused start:
  BridgeCoreClient keeps the refusal; every command throws it and none
  reaches the bindings (B049 rows 1-2). Its events stream is closed
the Rust slot after a refused start:
  start_in took the slot and returned on spawn's Err, so the slot is
  None; the actor thread returned and dropped Storage, so no
  connection holds the file (actor.rs:226-242, 261-289)
what a fresh start does over an empty file:
  Storage::open creates it, Session::new migrates, Start's settle
  finds no bound account and no keys: Phase::NoAccount { cause: None }
  -> ConnectScreen (session.rs:283-292, 711-717; main.dart:361)
what sign-out removes, for comparison:
  keyring, device_token, then every table (enrolment.rs:176-189)
what the composition root holds:
  main() builds one client and KeepcloneApp keeps it final; every
  screen gets it from PhaseRoute's widget.core
the files:
  keepclone.sqlite, with -wal and -shm beside it in WAL mode, and a
  -journal where SQLite last ran in rollback mode
```

## Implementation Strategy

Core:

- `keepclone-storage`: a native-only associated function that removes
  the database at a location with its `-wal`, `-shm` and `-journal`
  side files, a missing one not being an error. It never opens the
  file.
- `keepclone-core`: a native-only `start_over(location, secrets)`
  beside `sign_out` in `enrolment.rs`, exported from `lib.rs`: removes
  `KEYRING_ENTRY`, then `DEVICE_TOKEN_ENTRY`, then the database files
  (row 6), with an error type that says which step failed.
- Flutter binding: `start_over(database_path, read, write, remove)`,
  a sync function like `start` (frb runs it as a pool job), taking
  the same three callbacks so it builds the same `DartStore`. It holds
  the slot's guard for the whole call, refuses `CoreRunning` over a
  live actor (row 5), and runs the facade's future to the end on the
  calling thread. Its error is `CoreStartOverError { kind, message }`
  with kinds `CoreRunning`, `Keystore`, `Database`, in the shape of
  `CoreUnlockError`.
- Regenerate both halves (`doc/toolbox.md`'s regeneration row).

Shell:

- `CoreBindings.startOver` and the generated implementation.
- `BridgeCoreClient.startingOver({bindings, databasePath, store})`:
  awaits `bindings.startOver` over the store's callbacks, then answers
  `BridgeCoreClient.starting(...)`. A refusal is thrown and nothing
  is started.
- `KeepcloneApp` holds the current client in state and takes a
  `startOver` function that answers the next client; `PhaseRoute` is
  keyed by the client, so a new client draws a new route with no
  phase, a fresh listener and a fresh first start. `main()` hands it a
  function that calls `startingOver` and forwards the new client's
  core lines (`forwardCoreLines`).
- `PhaseRoute` takes `onStartOver`. Its handler asks the question,
  shows the spinner, awaits the root's function; a throw stops on the
  failure case. It sends nothing on the old client.
- `StartStop` gains `offersStartOver` (true for `noCore` and the new
  failure case) and the failure case (row 13). `_Stopped` draws the
  Start over button. The question is a function in `start_screen.dart`
  over `confirmStep`, which needs the app slice's first edge into
  `shared`.

Rejected on the way, besides the veto rows: start over as a
`Command` (there is no session to serve it); a third member on
`CoreClient` (the seam is two members on purpose, and this is not a
command); swapping `widget.core` inside `PhaseRoute` (every field it
holds would need resetting by hand, and a key resets them all).

## Files to Modify

```yaml
core/crates/keepclone-storage/src/lib.rs (and native.rs): remove a
  database and its side files; tests
core/crates/keepclone-core/src/enrolment.rs: start_over; tests
core/crates/keepclone-core/src/lib.rs: export it, native only
core/bindings/flutter/src/api.rs: start_over, CoreStartOverError
core/bindings/flutter/src/actor.rs: start_over_in over the slot; tests
core/bindings/flutter/src/frb_generated.rs: regenerated
mobile/packages/keepclone_core/lib/src/rust/**: regenerated
mobile/lib/core/core_bindings.dart: startOver on the interface and
  the generated class
mobile/lib/core/bridge_core_client.dart: startingOver
mobile/lib/start_screen.dart: offersStartOver, the failure case, the
  button, the question
mobile/lib/main.dart: KeepcloneApp holds and swaps the client;
  PhaseRoute keyed, onStartOver; main's startOver function
mobile/test/phase_route_test.dart: tests below; the new parameter
mobile/test/theme_mode_test.dart: the new parameter
mobile/test/auth/no_secret_is_rendered_test.dart: the new parameter
mobile/test/core/core_client_test.dart: the fake's startOver; tests
mobile/doc/slices/app/meta.yml: edge to shared via
  mobile/lib/shared/confirm_step.dart, with its why
mobile/doc/slices/app/app.md: the refusal table; a section on start
  over (what it removes, what stays, the restart in the process)
mobile/doc/slices/core/core.md: startingOver beside starting
core/doc/architecture/bindings.md: start_over, its guard, and why it
  is a pool job outside the actor
core/doc/architecture/storage.md: removing a database removes its
  side files
doc/recovery.md: a section "keepclone could not open its notes on
  this phone" - what Start over does and costs
```

## Task Checklist

1. Check the assumptions below against the tree; baseline the checks
   under Definition of done, in the log.
2. Storage crate. Claims:
   - removing a database removes the file and every side file present;
   - a location with none of them answers success;
   - a fresh open at that location afterwards is an empty database.
3. Facade. Claims, over an in-test secure store:
   - start over removes both entries and the files, in row 6's order;
   - a keystore refusal answers which step failed and leaves the files;
   - the theme's entry, or any other name, is not touched.
4. Binding. Claims, in the actor's tests with no Dart:
   - over a live actor, start_over answers CoreRunning and removes
     nothing;
   - after a start refused over a corrupt file, start_over then start
     spawns a session that settles NoAccount;
   - no start can spawn while start_over holds the slot.
5. Regenerate; run the bare-name check beside the regeneration row.
6. `BridgeCoreClient.startingOver`. Claims, over the test file's fake
   bindings:
   - the removal is asked before the start, with the same path;
   - a refused removal is thrown and no start is made.
7. Screen and route. Widget tests through `KeepcloneApp` or
   `PhaseRoute` over `FakeCoreClient`. Claims:
   - noCore shows Start over; every other refusal does not;
   - the question shows row 11's words, and Cancel, the barrier and
     back each remove nothing;
   - confirmed, the start-over function runs once, and the new
     client's start lands on the connect screen;
   - a failed removal shows row 13's sentence and the button again,
     renders nothing of the thrown value, and is logged once;
   - no command is sent on the old client from the tap to the swap;
   - the theme mode chosen before start over is still painted after.
8. Docs in the list above, in the same pass.
9. Definition of done.

## Boundaries

- **This task regenerates the binding, so it runs in a slot of its
  own**, after B049 has landed and never beside another regenerating
  task (`core/doc/architecture/bindings.md`, "`api.rs` and the two
  generated halves are a serial merge point").
- **One action, one question, nothing else new**: no link to
  Android's settings, no app log button, no "keep a copy". The
  milestone's goal is "Nothing new a person can do"; this task is in
  it only because the screen is a dead end.
- **Do not edit `_PhaseRouteState._attempt`** or its WARNING; B177's.
- **No other refusal changes**: B049's sentences, the keystore
  retries, Try again and its rules stay as they are.
- **`CoreClient` stays two members**, and start over is not a
  `Command`.
- **start_over never opens the database** and never runs while a
  live actor holds it. `start_in` and `dispatch_in` keep their
  meaning; their tests stay.
- **Do not touch `sign_out`, `confirmSignOut`, or the trash's
  questions.**
- **Remove nothing but the two entries and the database files**:
  `shell.theme_mode`, `shell.log_level` and `app_log.jsonl` stay.
- **The event stream never carries an error**, for the old client or
  the new one.
- **No sentence renders a thrown value**, a kind name, a path or a
  message.
- **The wasm binding and the browser are untouched**; the new facade
  and storage functions are native only.

## Definition of done

Product checks:

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && cargo build -p keepclone-flutter
cd core && cargo ndk -t x86_64 clippy -p keepclone-flutter -- -D warnings
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cd mobile/packages/keepclone_core && fvm flutter test
cairn arch check
```

A device walk is optional evidence, the lead's call: a garbage file
pushed over `keepclone.sqlite` on a phone, then the question, the
connect screen, and the log line.

Assumptions about the tree once B049 and B177 have landed, to check
before the first edit:

- `StartStop` has `schemaAhead`, `deviceFull`, `journalModeRefused`
  and `noCore`; `noCore` covers `CannotOpen`, `Stopped` and
  `NotStarted`, and no case offers Try again for a `CoreUnavailable`.
- `BridgeCoreClient` keeps the start's refusal and sends nothing to
  the bindings after it.
- `KeepcloneApp` is built in `main.dart`, `theme_mode_test.dart` and
  `phase_route_test.dart` only, and nothing reads its `core` but its
  own `build`.
- `CoreBindings` is implemented in `core_bindings.dart` and
  `core_client_test.dart` only.
- `ShellSecrets` implements the facade's `SecureStore`, so the
  facade function can take it as it is.
- `tokio` with its runtime is a dependency of the binding crate, or
  the actor's `runtime()` can be reused.
- `confirmStep` is the one yes-or-no question in `lib/shared/`.

## Risks

- **A pool job blocked on Dart callbacks.** `start` waits the same
  way, from the actor thread; if this one hangs, the device walk or a
  host run of the measure root would show it, and the call can move
  onto a short-lived thread of its own.
- **The route's key does not reset what the test expects.** The
  theme root above it must not be rebuilt from scratch; the theme
  claim in step 7 is what would show it.
- **The dialog outlives the route.** The question is shown on the
  route's context; a phase arriving while it is open is not possible
  here (no core), but the handler checks `mounted` after each await.
- **A file Android keeps open.** Unlinking an open file succeeds on
  Android and the new open makes a new file; the actor test over a
  corrupt file is the proof on the host.
- **The question's last paragraph alarms someone with a kit.** It
  says "without either"; the maintainer reads row 11.
