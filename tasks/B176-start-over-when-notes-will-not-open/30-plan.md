# B176 — plan

Written for RFC020 option b (accepted 2026-10-17): Start over removes
the database only, keeps both keys, and binds the fresh database to the
account again. Read against `efe947c0`.

## Open to veto

Defaults taken in preparation, under a lead. Each row: what was
chosen, what was rejected, and why. None carries a signal.

```yaml
1_a_button_not_a_pointer:
  chosen: a Start over button on the start screen, behind one question
  rejected: the sentence names Android's Settings → Apps → keepclone →
    Storage → Clear storage, and nothing is built
  why: Clear storage deletes the keys too and warns about nothing; the
    milestone wants a stuck state the person can act on
2_which_refusals_offer_it:
  chosen: noCore only - CannotOpen, Stopped, NotStarted, the shared
    "could not open" sentence
  rejected: also schemaAhead, deviceFull, journalModeRefused
  why: install the newer version, free space, and storage without the
    log each have a cure that loses nothing, or one start over would
    not give. Under b a needless start over (a crash an update would
    cure) costs only the unsynced changes, which the question names
3_one_call_no_new_phase:
  chosen: one facade function, start_over, removes the database files
    and binds the fresh database from the kept keyring and the address
    entry, before any session exists. The next start then settles
    Enrolled through the unchanged phase_holding, and the opening
    screen sends Open, whose bootstrap downloads the notes
  rejected: (a) a NoAccountCause for "no database, keys kept" and a
    rebind command (the engineering review's shape); (b) Start's settle
    binds an unbound database on its own whenever the keys are there
  why: the binding is local - the settings id comes from the keyring,
    the address from the entry, and the token is already in the
    store - so no server call needs a phase to wait in. (a) adds a
    phase, a command, a regenerated vocabulary and a screen state for
    a step with no network; (b) makes every Start, on every platform,
    write to the database for a state only start over creates
4_the_address_entry:
  chosen: a third SecureStore entry, SERVER_BASE_URL_ENTRY =
    "server_base_url" (the meta row's name, one concept one name),
    written by bind after the database rows and before the token,
    removed by sign_out after the token and before the tables. The
    server's drop leaves it, as it leaves the keyring. The meta row
    stays, and opening_reads keeps reading the database's copy
  rejected: (a) the address in the entry only, the meta row dropped;
    (b) the person types the address again
  why: (a) moves every reader of the row and a keychain read onto the
    open path for a value the database already holds (account.md:
    "a keychain read may need the user present"); the entry is the
    copy that survives the database, read only by start_over. (b) a
    person without the kit may not know the address (the user review)
5_what_start_over_binds:
  chosen: account_settings_id from the kept keyring and server_base_url
    from the entry; no device_id row, and the token is neither read nor
    written. Without a keyring that decodes or without the entry, it
    removes the files and binds nothing, and the start lands where
    phase_holding says (the connect screen); no extra words for that
  rejected: (a) mint a device id; (b) read this device's id back from
    the server's device list; (c) refuse to remove when it cannot bind
  why: (a) a minted id is one the account does not list
    (own_device_id's comment); with none held, is_this_device falls back
    to the server's current flag (application/devices.rs:67-81), as
    after a move. (b) a server call for a fallback that already works.
    (c) the broken file is the problem the button exists for; the kept
    keyring still opens the account with an API key alone
    (open_stored). The entry-less case is a phone enrolled before this
    build, and nothing has shipped. A token-less store (a drop before
    the file broke) rebinds to exactly the dropped state:
    NoAccount { cause: SignedOut }
6_order_inside_start_over:
  chosen: read the keyring and the address entry first; a store that
    refuses or is unavailable answers Keystore and removes nothing.
    Then remove the files, then open, migrate, write the two rows and
    close. Each step is safe to repeat; a missing file is not an error
  rejected: remove first, read after
  why: a keystore that does not answer (slow after boot) must not cost
    the file while nothing can be bound to the new one
7_refused_while_a_core_runs:
  chosen: the binding's start_over holds the slot's guard for the
    whole call and answers CoreRunning, removing nothing, over a live
    actor. A dead one (Stopped) is not live; the slot is left for the
    next start to replace
  rejected: trust the shell to call it only after a refused start
  why: deleting a database a session holds open is the one way this
    function could break a working account; the guard also stops a
    start from spawning while the files go
8_where_the_binding_runs_it:
  chosen: a plain (non-async) binding function, a pool job like
    start; it runs the facade future on a short-lived thread of its
    own over a current-thread runtime (actor.rs runtime()), building
    the same ShellSecrets over a DartStore from the three callbacks,
    and waits for its answer while holding the guard, as start waits
    on the actor's opening. Error: CoreStartOverError { kind, message }
    with kinds CoreRunning, Keystore, Database, in CoreUnlockError's
    shape
  rejected: async fn on frb's runtime (a std guard cannot be held
    across an await, and dropping it lets a start in between); running
    the future on the pool thread itself
  why: the Dart callbacks then answer into a thread the binding owns,
    the shape the actor thread already has
9_restart_in_the_running_app:
  chosen: KeepcloneApp holds the current client in state and takes a
    startOver function that answers the next client; PhaseRoute is
    keyed by the client, so a new client draws a fresh route, listener
    and first start. main() hands it a function that calls
    BridgeCoreClient.startingOver and forwards the new client's core
    lines
  rejected: end on "Close keepclone and open it again"; swap
    widget.core inside PhaseRoute
  why: a refused spawn leaves the slot empty, so a second start in the
    process spawns over the new file; Android may resume the same
    activity, so main() would not run again. A key resets every field
    the route holds; a swap by hand would have to reset each
10_what_stays:
  chosen: keyring, device_token, server_base_url, shell.theme_mode,
    shell.log_level and app_log.jsonl stay; only keepclone.sqlite and
    its -wal, -shm and -journal go
  rejected: remove everything, as Clear storage does
  why: RFC020 b keeps the keys; sign-out keeps the device's
    preferences; the log is how a helper reads why the notes would
    not open. Pictures are rows in the database (attachments.md), so
    no file beside it is left behind
11_screen_and_button:
  chosen: noCore keeps its sentence and gains a FilledButton "Start
    over" where Try again sits for other refusals
  rejected: a second sentence naming the cost; "Reset", "Clear this
    device", "Remove notes"
  why: the cost belongs in the question, read at the moment of the
    choice; the label says what the person gets
12_question:
  chosen:
    title: "Start over?"
    message: |-
      Every note on this device is removed. You stay signed in, and
      the notes that reached the server download again.

      Changes that have not reached the server yet are lost.
    action: "Start over and delete"
    cancel: "Cancel" (confirmStep's own)
  rejected: the sign-out question word for word; RFC020 a's words with
    the kit paragraph
  why: built on confirmSignOut's first two paragraphs and its "<verb>
    and delete" button; "You stay signed in" is what makes it differ
    from signing out, and no key goes, so the kit does not apply
13_while_it_runs:
  chosen: the start screen's spinner and "Starting…", then the opening
    screen's "Opening your account…" as the new route settles Enrolled
  rejected: a sentence of its own ("Removing…")
  why: nothing new on the screen; the removal is short and the screens
    after it already say what happens
14_failure_sentence:
  chosen: a StartStop case "keepclone could not remove the notes on
    this phone." with the Start over button under it again, for every
    kind of CoreStartOverError
  rejected: Try again; the noCore sentence unchanged
  why: start_over is safe to repeat (row 6) and the button repeats it;
    the noCore sentence alone would hide that the removal failed
15_log_lines:
  chosen: INFO "the person started over on this phone" once the
    removal answered; WARNING "starting over failed: <kind>:
    <message>" on a failure, both under PhaseRoute
  rejected: no line
  why: a helper reading the shared log needs to know the database was
    replaced. No path, entry value or server address is in either
    (mobile/CLAUDE.md, Logging)
16_records:
  chosen: a dated revision on ADR-0008 (what the keychain holds) says
    the server address joins as a copy that survives the database,
    from RFC020 b; no new ADR. account.md's "four things a device
    holds" and doc/encryption.md, doc/security.md say the same
  rejected: a new ADR; no record at all
  why: ADR-0008 is where the keyring joined the token the same way
    (its 2026-08-02 revision); r1 ("identifies but does not authorize,
    so it can stay in plain SQLite") still holds for the meta row,
    which stays
17_host_proof_of_the_binding:
  chosen: a test file of its own under mobile/tool/measure/ that needs
    the library and nothing else, over the real binding: a start
    refused over a corrupt file, then start over, then a start that
    settles a phase
  rejected: only the Rust actor tests, and a device walk
  why: whether Dart callbacks answer while a pool job waits is a
    property of the bridge, which no Rust test and no widget test
    reaches; one process holds one session, so it is its own file
```

Sentences on the start screen and not changed here: "Starting…",
"The phone's keystore is slow to answer. Still trying…", the two
keystore sentences, "keepclone did not start. Try again.", B049's
three, "keepclone could not open its notes on this phone.", "Try
again".

## Lines with the neighbours

```yaml
B049, B177, B205: landed. B049 gave the kinds and keeps the start's
  refusal; B177 owns _attempt's catch; B205 put Sign out on the
  opening screen.
B045: in progress, regenerates the binding (an #[frb(sync)] function).
  api.rs and the generated halves are a serial merge point: this task
  does not run beside it or any other regenerating task.
T105: ready, edits keepclone-storage/tests/support/temporary_database.rs
  and tests/storage.rs. This task adds tests to tests/storage.rs; the
  later one merges.
F105, F138: backlog, both change sign_out or the drop. They will find
  the third entry.
D036, D040: wait for a regeneration; not folded in here.
```

| file | B176 |
|---|---|
| `core/crates/keepclone-storage/src/lib.rs`, `native.rs` | remove a database and its side files |
| `core/crates/keepclone-core/src/ports.rs` | `SERVER_BASE_URL_ENTRY` |
| `core/crates/keepclone-core/src/enrolment.rs` | bind writes the entry, sign_out removes it; `start_over` |
| `core/crates/keepclone-core/src/storage.rs` | the stranding comment rewritten |
| `core/crates/keepclone-core/src/lib.rs` | exports, `start_over` native only |
| `core/bindings/flutter/src/api.rs`, `actor.rs` | `start_over`, `CoreStartOverError` |
| generated halves (both) | regenerated |
| `mobile/lib/core/core_bindings.dart`, `bridge_core_client.dart` | `startOver`, `startingOver` |
| `mobile/lib/start_screen.dart`, `main.dart` | button, question, failure case, root swap |

## Analysis

```yaml
the screen today:
  _attempt catches the start's refusal and StartStop.of maps every
  CoreUnavailable that is not one of B049's three to noCore, which
  draws its sentence and no button (start_screen.dart:63-69, 94-103,
  180-205)
the client after a refused start:
  BridgeCoreClient keeps the refusal; every command throws it and none
  reaches the bindings; its events stream closes empty
  (bridge_core_client.dart:36-48, 75-88, 152-160)
the Rust slot after a refused start:
  start_in held the guard and the spawn's Err left the slot None
  (actor.rs:232-249); a dead actor stays in the slot until the next
  start replaces it (189-197). The actor thread returned and dropped
  Storage, so no connection holds the file (272-303)
what a fresh start does over a database bound by start_over:
  Storage::open creates nothing new, Session::new migrates, Start's
  settle reads bound, keyring and token: Enrolled (session.rs:301-312,
  753-759) -> OpeningScreen sends Open -> opening_reads takes the
  address from the meta row (enrolment.rs:573-595) -> the bootstrap
  downloads every note. Offline is an outcome of Open, not a failure
what binding needs, read off bind (enrolment.rs:400-427):
  the settings id = settings_id(&keyring.id_key); the address; the
  device id only on a database that had none, and own_device_id
  already answers None for one (account/devices.rs:94-101). The CRDT
  peer id is a meta row too and is minted on the first open
  (keepclone-sync/src/peer.rs:26-40): a fresh one is always safe
what sign-out and the drop remove today:
  sign_out: keyring, device_token, then every table (enrolment.rs:
  196-210). The drop: device_token alone (session.rs:605-629)
which tests name the store's entries:
  tests in keepclone-core assert the exact set of entry names after an
  enrolment, a drop or a sign-out: tests/session.rs (11),
  tests/enrolment.rs (5), tests/plain_http.rs (2),
  tests/live_session.rs (1), by `secrets.names()`. Those after a bind
  or a drop gain the address entry
the files:
  keepclone.sqlite, with -wal and -shm beside it in WAL mode
  (keepclone-storage/src/lib.rs:199-238), and a -journal where SQLite
  last ran in rollback mode
```

## Implementation Strategy

Core:

- `keepclone-storage`: a native-only associated function that removes
  the database at a location with its `-wal`, `-shm` and `-journal`
  side files, a missing one not being an error. It never opens the
  file. Its error is the crate's, with a variant for the file system.
- `keepclone-core/ports.rs`: `SERVER_BASE_URL_ENTRY`, with why it is
  in the store (it survives the database) and that it authorizes
  nothing.
- `enrolment.rs`: `bind` writes the entry after `set_server_base_url`
  and before the token; `sign_out` removes it after the token and
  before the tables. A native-only free function
  `start_over(location, secrets)` beside `sign_out`, exported from
  `lib.rs`, in row 6's order, reusing `set_account_settings_id` and
  `set_server_base_url`; its error says which step failed.
- `storage.rs:46-48`: the comment says the database leaves while the
  keyring stays only through `start_over`, which binds the new one to
  it, so no account is stranded; `clear_account_data` stays
  crate-private.
- Flutter binding: `start_over(database_path, read, write, remove)`
  per rows 7 and 8, and `CoreStartOverError`. `start_in` and
  `dispatch_in` unchanged. Regenerate both halves.

Shell:

- `CoreBindings.startOver` and the generated implementation.
- `BridgeCoreClient.startingOver({bindings, databasePath, store})`:
  awaits `bindings.startOver` over the store's callbacks, then answers
  `BridgeCoreClient.starting(...)`. A refusal is thrown and nothing
  is started.
- `KeepcloneApp` and `PhaseRoute` per row 9. `PhaseRoute` takes
  `onStartOver`; its handler asks the question, shows the spinner,
  awaits the root's function, and stops on row 14's case on a throw.
  It sends nothing on the old client.
- `StartStop` gains whether it offers Start over (noCore and row 14's
  case) and row 14's case. `_Stopped` draws the button. The question
  is a function in `start_screen.dart` over `confirmStep`, which needs
  the app slice's first edge into `shared`.

Rejected on the way, besides the veto rows: start over as a `Command`
(there is no session to serve it); a third member on `CoreClient` (the
seam is two members on purpose, and this is not a command).

## Files to Modify

```yaml
core/crates/keepclone-storage/src/lib.rs, native.rs: the removal and
  its error; tests in tests/storage.rs
core/crates/keepclone-core/src/ports.rs: the entry
core/crates/keepclone-core/src/enrolment.rs: bind, sign_out,
  start_over
core/crates/keepclone-core/src/storage.rs: the comment
core/crates/keepclone-core/src/lib.rs: exports
core/crates/keepclone-core/src/account/devices.rs: own_device_id's
  comment names start over beside the move
core/crates/keepclone-core/tests/enrolment.rs: the entry's claims;
  start_over's
core/crates/keepclone-core/tests/session.rs, plain_http.rs,
  live_session.rs: entry-name assertions after a bind or a drop
core/bindings/flutter/src/api.rs: start_over, CoreStartOverError
core/bindings/flutter/src/actor.rs: start_over_in over the slot; tests
core/bindings/flutter/src/frb_generated.rs: regenerated
mobile/packages/keepclone_core/lib/src/rust/**: regenerated
mobile/lib/core/core_bindings.dart: startOver on the interface and
  the generated class
mobile/lib/core/bridge_core_client.dart: startingOver
mobile/lib/core/secure_store_adapter.dart: the doc comment's "two
  entries"
mobile/lib/start_screen.dart: the Start over flag, row 14's case, the
  button, the question
mobile/lib/main.dart: KeepcloneApp holds and swaps the client;
  PhaseRoute keyed, onStartOver; main's startOver function
mobile/test/phase_route_test.dart, theme_mode_test.dart,
  auth/no_secret_is_rendered_test.dart: the new parameters; tests
mobile/test/core/core_client_test.dart: the fakes' startOver; tests
mobile/tool/measure/<a new file>: row 17
mobile/doc/slices/app/meta.yml: edge to shared via
  mobile/lib/shared/confirm_step.dart, with its why
mobile/doc/slices/app/app.md: the refusal table; a section on start
  over (what goes, what stays, the restart in the process)
mobile/doc/slices/core/core.md: startingOver beside starting
core/doc/architecture/bindings.md: start_over, its guard, its thread
core/doc/architecture/storage.md: removing a database removes its
  side files
core/doc/architecture/account.md: the things a device holds; start
  over beside the rejoin and the move
doc/adr/0008-auth-token-in-secure-storage.md: row 16's revision
doc/encryption.md (~394-398), doc/security.md (~286-290): what the
  keychain holds
doc/recovery.md: a section "keepclone could not open its notes on
  this phone" - what Start over does and costs
doc/toolbox.md: the measure row names the new file
```

## Task Checklist

1. Check the assumptions below against the tree; baseline the checks
   under Definition of done, in the log.
2. Storage crate. Claims:
   - removing a database removes the file and every side file present;
   - a location with none of them answers success;
   - a fresh open at that location afterwards is an empty database.
3. The entry, over the in-test store. Claims:
   - an enrolment leaves the entry holding the address the database
     holds, and is written before the token;
   - a sign-out leaves no entry of the three;
   - the server's drop leaves the keyring and the entry;
   - an enrolment refused before bind writes no entry.
   Existing tests that assert the set of names keep their claim with
   the entry added; none is deleted.
4. Facade `start_over`. Claims, over the in-test store:
   - over keys and a corrupt file, the next session's Start settles
     Enrolled and Open's bootstrap downloads what the server holds;
   - keyring, token and entry are untouched, and so is any other name;
   - with no token (a drop before), the next Start settles NoAccount
     with cause SignedOut;
   - a token the server refuses at Open's bootstrap ends NoAccount
     with cause SignedOut, as today;
   - with no keyring that decodes, or no entry, the files go and the
     next Start settles NoAccount with no cause;
   - a store that refuses the read removes nothing;
   - a device list after start over marks this device by the server's
     current flag.
5. Binding. Claims, in the actor's tests with no Dart:
   - over a live actor, start_over answers CoreRunning and removes
     nothing;
   - after a start refused over a corrupt file, start_over then start
     spawns a session;
   - over a dead actor, start_over runs;
   - no start can spawn while start_over holds the slot.
6. Regenerate; run the bare-name check beside the regeneration row.
7. `BridgeCoreClient.startingOver`. Claims, over the test file's fake
   bindings:
   - the removal is asked before the start, with the same path;
   - a refused removal is thrown and no start is made.
8. Screen and route. Widget tests through `KeepcloneApp` or
   `PhaseRoute` over `FakeCoreClient`. Claims:
   - noCore shows Start over; every other refusal does not;
   - the question shows row 12's words, and Cancel, the barrier and
     back each remove nothing;
   - confirmed, the start-over function runs once, and the new
     client's start draws the phase it settles (the opening screen
     for Enrolled);
   - a failed removal shows row 14's sentence and the button again,
     renders nothing of the thrown value, and is logged once;
   - no command is sent on the old client from the tap to the swap;
   - the theme mode chosen before start over is still painted after.
9. Row 17's host test. Claim: over the real library, a corrupt file
   refused at start is removed by start over, and the next start
   answers a phase.
10. Docs in the list above, in the same pass.
11. Definition of done.

## Boundaries

- **This task regenerates the binding, so it runs in a slot of its
  own**: never beside B045 or another regenerating task
  (`core/doc/architecture/bindings.md`, "`api.rs` and the two
  generated halves are a serial merge point").
- **No new `Command`, `Phase`, `NoAccountCause` or `Failure`**:
  `application/messages.rs` and `application/session.rs` are not
  edited.
  `phase_holding`, `settle` and `the_server_signed_this_device_out`
  keep their meaning.
- **`opening_reads` keeps reading the address from the database.** The
  entry is read by `start_over` alone.
- **One action, one question, nothing else new**: no link to
  Android's settings, no log button on the start screen, no "keep a
  copy". The milestone's goal is "Nothing new a person can do"; this
  task is in it only because the screen is a dead end.
- **Do not change `_PhaseRouteState._attempt`** or its WARNING.
- **No other refusal changes**: B049's sentences, the keystore
  retries, Try again and its rules stay as they are.
- **`CoreClient` stays two members**, and start over is not a
  `Command`.
- **start_over never runs while a live actor holds the database.**
  `start_in` and `dispatch_in` keep their meaning; their tests stay.
- **`sign_out` gains only the entry's removal.** `confirmSignOut`, the
  opening screen's Sign out and the trash's questions are not touched.
- **Remove nothing but the database files**: the three entries,
  `shell.theme_mode`, `shell.log_level` and `app_log.jsonl` stay.
- **The event stream never carries an error**, for the old client or
  the new one.
- **No sentence renders a thrown value**, a kind name, a path or a
  message; **no log line carries the server address** or an entry's
  value.
- **The wasm binding is untouched.** The removal and `start_over` are
  native only; the entry written by `bind` is shared code and must
  still build for the browser.

## Definition of done

Product checks:

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && cargo build --target wasm32-unknown-unknown -p keepclone-wasm
cd core && cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm -- -D warnings
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
cd core && cargo build -p keepclone-flutter
cd core && cargo ndk -t x86_64 clippy -p keepclone-flutter -- -D warnings
cd mobile/packages/keepclone_core && fvm flutter test
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cd mobile && fvm flutter test tool/measure/<row 17's file>
cairn arch check
```

With the regeneration row's second run and bare-name check
(`doc/toolbox.md`).

A device walk is optional evidence, the lead's call (the `cargo ndk`
build row, then `fvm flutter build apk --debug`): on an enrolled
phone, garbage pushed over `keepclone.sqlite`, then the question, the
opening screen, the notes back, and the log line.

Assumptions about the tree at `efe947c0`, to check before the first
edit:

- `StartStop.of` maps every `CoreUnavailable` other than B049's three
  kinds to `noCore`, and no case offers Try again for one.
- `BridgeCoreClient` keeps the start's refusal and sends nothing to
  the bindings after it.
- `KeepcloneApp` is built in `main.dart`, `theme_mode_test.dart` and
  `phase_route_test.dart` only, and nothing reads its `core` but its
  own `build`.
- `CoreBindings` is implemented in `core_bindings.dart` and
  `core_client_test.dart` only.
- `ShellSecrets` implements the facade's `SecureStore`, and
  `actor.rs`'s `runtime()` builds a current-thread runtime that can
  drive it.
- `bind` is the only writer of `server_base_url` and of
  `DEVICE_TOKEN_ENTRY` outside `put_back`; `sign_out` the only place
  both keys are removed.
- `server_base_url` the meta row is read only by `opening_reads`.
- The settings id `bind` writes is `settings_id(&keyring.id_key)`, and
  nothing else in a fresh database is needed for `Open`'s bootstrap.
- `confirmStep` is the one yes-or-no question in `lib/shared/`, and
  the app slice has no edge to `shared` yet.
- `keepclone-wasm` depends on `keepclone-core`, so the wasm rows
  compile `enrolment.rs`.

## Risks

- **A pool job waiting on Dart callbacks.** No binding function does
  that today: `start` waits on the actor's opening, which reads no
  entry. Row 8's own thread is the mitigation; row 17's host test is
  what would show a hang.
- **The server treats a known device reading from zero oddly.** A
  rejoin does the same with the same device row
  (`doc/architecture/sync-loop.md`, "A device that rejoins starts the
  log over"), and an empty database has nothing to push. Step 4's
  bootstrap claim and the device walk would show it.
- **The route's key does not reset what the test expects.** The theme
  root above it must not be rebuilt from scratch; the theme claim in
  step 8 is what would show it.
- **The dialog outlives the route.** The question is shown on the
  route's context; no phase can arrive while it is open (no core), but
  the handler checks `mounted` after each await.
- **A file Android keeps open.** Unlinking an open file succeeds on
  Android and the new open makes a new file; the actor test over a
  corrupt file and row 17's host test are the proof on the host.
- **A bind step that fails after the removal** (no room, a keystore
  that answers the read and then the open fails) leaves an empty,
  unbound database. The screen offers Start over again (row 14), which
  binds it; an app closed instead lands on the connect screen with the
  keys kept. Step 4's claims cover the repeat.
