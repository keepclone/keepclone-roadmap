# B049 — plan

## Open to veto

Defaults taken in preparation, under a lead. Each row: what was
chosen, the alternative rejected, and why.

```yaml
1_where_the_reason_is_kept:
  chosen: BridgeCoreClient keeps the refusal start() threw
  rejected: the actor's slot keeps it, and dispatch answers it
    instead of NotStarted
  why: the client already receives the refusal and is the one place
    that orders commands after the start; the slot would hold a
    second copy of a past error in a global
2_no_dispatch_after_a_refused_start:
  chosen: no command reaches dispatch; each throws the kept refusal,
    inside the lane and beside it
  rejected: dispatch, then swap a NotStarted answer for the refusal
  why: the swap ties the client to one kind's meaning, and dispatch
    has nothing to add when there is no core
3_two_new_kinds:
  chosen: CoreUnavailableKind gains SchemaAhead and DeviceFull
  rejected: Dart reads the message text; or SchemaAhead alone
  why: errors are types, not strings (core/CLAUDE.md); a full phone
    is the one cause the person can fix alone, and the facade
    already names it
4_the_open_maps_both_steps_alike:
  chosen: a Session::new error that is a storage error goes through
    storage_refused, as Storage::open's does
  rejected: map Storage::open only
  why: SchemaAhead and DeviceFull come from the migrate inside
    Session::new; mapping open alone leaves both CannotOpen
5_sentence_schema_ahead:
  chosen: "The notes on this phone were saved by a newer version of
    keepclone. Install that version again to open them."
  rejected: a sentence that names the schema numbers
  why: a person cannot map a schema number to an app version; both
    numbers are in the log on the phone
6_sentence_device_full:
  chosen: "This phone has no room left for keepclone's notes. Free
    some space, then close keepclone and open it again."
  rejected: a Try again button
  why: Try again sends Command.start over the same client, which
    cannot open a new core; reopening runs start() again. A new core
    inside the running app is B176's question
7_sentence_journal_mode_refused:
  chosen: "This phone's storage cannot keep keepclone's notes
    safely."
  rejected: keep the shared sentence
  why: clearing the data would not cure it (T054), so B176 must not
    offer that here; a sentence of its own is what lets it tell
8_sentence_every_other:
  chosen: CannotOpen, Stopped, NotStarted keep "keepclone could not
    open its notes on this phone." unchanged
  rejected: reword it now
  why: B176 rewrites it with the way off; two rewrites cost two
    rounds of test edits
9_no_try_again:
  chosen: no Try again for any CoreUnavailable
  rejected: a Try again for the new kinds
  why: B048's rule; Command.start cannot bring a core back
10_a_start_that_threw_something_else:
  chosen: kept and thrown as it is, so it reads "keepclone did not
    start. Try again."
  rejected: wrap it as CannotOpen
  why: wrapping invents a kind; frb raises such a throw only on a
    panic in start itself, outside the actor's thread
```

Sentences already on the start screen and not changed here:
"Starting…", "The phone's keystore is slow to answer. Still trying…",
the two keystore sentences, "keepclone did not start. Try again.",
"Try again".

No signal: no ADR or principle is touched, nothing is hard to undo,
and the scope stays on the start screen and the binding's refusal.

## Lines with the neighbours

```yaml
B049: says why. The reason reaches the screen as a kind and a
  sentence; the exact message stays in the log.
B176: what the person can do about it - the start-over action, which
  refusals offer it, and whether the app restarts the core itself.
  B049 adds no action that clears data or creates a new core.
B177: which errors count as a refused start. It moves the catch in
  _PhaseRouteState._attempt; B049 does not edit _attempt or
  StartStop.of's signature (Object in, StartStop out).
```

Files more than one of them touch:

| file | B049 | B176 | B177 |
|---|---|---|---|
| `mobile/lib/start_screen.dart` | sentences | start-over action | — |
| `mobile/test/phase_route_test.dart` | new tests | new tests | new tests |
| `mobile/doc/slices/app/app.md` | refusal table | refusal table | likely not |

B049 does not edit `mobile/lib/main.dart`; B176 and B177 both do.

Order: B049 before B176 (a dependency). B177 can go either side; it
meets B049 only in tests added to `phase_route_test.dart`.

B049 is the only one of the three that edits `api.rs` and regenerates
the binding; Boundaries says what that obliges.

## Analysis

```yaml
the path today, for a database a newer build wrote:
  actor.rs open (300-312): Storage::open succeeds; Session::new runs
    Enrolment::new -> storage.migrate() -> StorageError::SchemaAhead,
    wrapped EnrolmentError::Storage, mapped cannot_open -> CannotOpen
  actor.rs spawn (109-128) answers it; start_in leaves the slot None
  api.rs start throws it to Dart as CoreUnavailable(cannotOpen, "the
    database is at schema version N, this build knows M")
  bridge_core_client.dart 42, 80-81: logged at WARNING under
    BridgeCoreClient, then dropped; the lane starts
  main.dart _attempt: startSession() -> dispatch -> empty slot ->
    CoreUnavailable(notStarted); logged under PhaseRoute;
    StartStop.of -> noCore
  start_screen.dart: the shared sentence, no button
DeviceFull: the facade's StorageError::DeviceFull (storage.rs:97-99,
  from SQLITE_FULL) takes the same road through Session::new and reads
  CannotOpen
JournalModeRefused: already its own kind from Storage::open
  (api.rs:192-202), but StartStop.of maps every CoreUnavailable to
  noCore
the log: WARNING is kept at the default level (Information), so the
  exact message is already in the log on the phone
the handle: CoreStorage's own CoreStorageErrorKind already has
  SchemaAhead; one concept, one name
```

## Implementation Strategy

Core, in the Flutter binding only:

- `CoreUnavailableKind` gains `SchemaAhead` and `DeviceFull`, each
  with a doc comment saying what it means and that `message` keeps
  the core's text.
- `storage_refused` maps the facade's `SchemaAhead` and `DeviceFull`
  to them; everything else as today.
- `open` maps a `Session::new` error that is
  `EnrolmentError::Storage(_)` through `storage_refused`, and any other
  through `cannot_open`.
- Regenerate both halves (`doc/toolbox.md`'s regeneration row) and
  commit what it writes.

Shell:

- `BridgeCoreClient` keeps what `start()` threw. A command sent after
  it, by either path in `send`, throws that value and is not handed
  to the bindings. The stream still closes empty; the one WARNING
  stays.
- `StartStop` gains three cases (rows 5-7); `of` maps the kinds;
  every other `CoreUnavailable` stays `noCore`.

Rejected on the way, besides the veto rows: a `CoreUnavailable` that
carries the facade's `StorageError` whole (a second error vocabulary
across the bridge for two cases); clearing the slot's refusal on a
timer or on a second `start()` (no such state exists in row 1's
choice).

## Files to Modify

```yaml
core/bindings/flutter/src/api.rs: the two kinds; storage_refused
core/bindings/flutter/src/actor.rs: open's mapping; the ahead test
  renamed and re-asserted; new tests below
core/bindings/flutter/src/frb_generated.rs: regenerated
mobile/packages/keepclone_core/lib/src/rust/**: regenerated
mobile/lib/core/bridge_core_client.dart: keep and throw the refusal;
  class and method comments
mobile/lib/core/core_client.dart: events' comment ("every command
  answers that") names the start's own refusal
mobile/lib/core/core_bindings.dart: start's comment, if it names
  NotStarted or the drop
mobile/lib/start_screen.dart: three cases
mobile/test/core/core_client_test.dart: the refused-start test
mobile/test/phase_route_test.dart: tests below
core/doc/architecture/bindings.md: "start() answers a Future ...":
  the kinds paragraph and "The shell absorbs that refusal" (each
  command now throws the start's own reason)
core/doc/architecture/storage.md:250-256: SchemaAhead and DeviceFull
  have kinds of their own from start
mobile/doc/slices/app/app.md: the refusal table under "A start the
  keystore did not answer"
doc/toolbox.md:1142-1148: the log line and the sentence a downgraded
  APK now shows
```

## Task Checklist

1. Baseline from `core/` and `mobile/`: the checks under Definition
   of done, recorded in the log.
2. The two kinds, `storage_refused`, `open`'s mapping. Rust tests,
   each proving one claim:
   - a start over a database ahead of this build is refused
     `SchemaAhead`, and its message names both versions;
   - a `DeviceFull` from the database is refused `DeviceFull`;
   - a file that cannot be created is still `CannotOpen`, and the
     journal-mode tests pass unchanged.
3. Regenerate; run the bare-name check row beside it in
   `doc/toolbox.md`.
4. `BridgeCoreClient`. The updated refused-start test claims:
   - nothing goes uncaught and the stream closes with no error;
   - a lane command and one sent beside the lane each throw the
     start's own refusal;
   - no command reaches the bindings after a refused start;
   - the refusal is logged once.
   A started core's commands still reach `dispatch` in order (the
   existing tests).
5. `StartStop`. Widget tests through `PhaseRoute`
   over `FakeCoreClient` throwing each kind from `Command.start`:
   - each of the three kinds shows its sentence, no Try again, and
     one start was sent;
   - `cannotOpen`, `stopped` and `notStarted` show the unchanged
     sentence;
   - no new kind's message or kind name is rendered (extend "no
     refusal is rendered as the value it threw").
6. Comments and docs in the list above, in the same pass.
7. Definition of done.

## Boundaries

- **This task regenerates the binding, so it runs in a slot of its
  own**, never at the same time as another task that regenerates
  (`core/doc/architecture/bindings.md`, "`api.rs` and the two
  generated halves are a serial merge point"). T061 regenerates and
  is running now; B049 starts from the main that holds T061.
- **Do not touch `mobile/lib/main.dart`.** `_PhaseRouteState._attempt`,
  its catch and its WARNING are `B177`'s; the flow is `B176`'s.
- **Add no new thing a person can do on the start screen**: no
  button, no link to the app log. The milestone's goal is "Nothing
  new a person can do".
- **Do not add a way off the device**: no clearing, no new
  `BridgeCoreClient`, no second `bindings.start` from the screen.
  `B176`'s.
- **Do not change the actor's slot or `dispatch_in`.** An empty slot
  still answers `NotStarted` in Rust; the actor tests asserting it
  stay.
- **The event stream never carries an error.** `_nothingRaised` and
  the stream's shape stay as they are.
- **No sentence renders a thrown value**, a kind name, a message or a
  number. The exact reason goes to the log only.
- **Do not touch `lib/auth/opening_screen.dart`** or the account-open
  refusals `7a590648` and `02de26ec` changed: they come after a start
  that landed.
- **Do not touch the wasm binding** (`core/bindings/wasm/`) or the
  `CoreStorage` handle's kinds.
- **The keystore cases keep `B048`'s retries, sentences and Try
  again.**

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

A device walk is optional evidence, the lead's call: the toolbox's
downgrade (a newer APK, then an older one) on a phone, showing the
`SchemaAhead` sentence and the log line.

Assumptions about the tree at `7a590648`, to check before the first
edit:

- `CoreUnavailableKind` is read in `mobile/lib/` only through
  `kind.name` (`main.dart` `_described`, `bridge_core_client.dart`
  `_described`); no exhaustive `switch` over it exists.
- `CoreUnavailable::storage_refused` and `cannot_open` are called only
  in `actor.rs` and `api.rs`.
- `EnrolmentError` and `StorageError` are both exported from
  `keepclone_core`'s `lib.rs`, so the binding names nothing behind the
  facade.
- `FakeCoreClient` can throw a `CoreUnavailable` from `Command.start`,
  as `phase_route_test.dart:712-737` does.

## Risks

- **A test elsewhere relied on `NotStarted` after a refused start.**
  `fvm flutter test` would show it; the claim it made is then the
  start's own refusal.
- **The regeneration moves more than the enum.** The generated diff
  should touch the kind enum's encoders only; anything else means the
  local generator differs from the pinned one (`doc/toolbox.md`).
- **`DeviceFull` cannot be provoked at a real start on the host.** Its
  proof is the mapping; that `open` routes the migrate's refusals
  through it is proven by `SchemaAhead`, which takes the same road.
- **The sentence for row 6 says "close keepclone".** If Android
  resumes the same activity, `main()` does not run again and the
  screen stays. Swiping the app away ends the process; the sentence
  is true for that.
