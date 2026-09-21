# Bridge the application API and hand the shell a core_client it can fake

# Abstract

The Flutter binding exposes crypto and a storage handle only; nothing of
the application API crosses it, and there is no Dart interface a screen
can be written against or a test can fake.

# Context

Unit 4 of `F100`, and the contract everything under it rests on. It
bridges what `F107`, `F108`, `F109` and `T026` built, regenerates both
halves, and hands the shell a **hand-written Dart interface** with
hand-written fakes and a widget-test harness over them. No screen is in
scope.

**This is a serial point, and it stays one for the project's life.**
`core/bindings/flutter/src/api.rs` plus the committed generated halves
are about 5 500 lines across two languages; `U008` measured a `generate`
at 15-21 s and found that two people adding a field to the application
API in the same week merge generated code. So: this unit lands alone, and
**every later unit that needs a new message goes through a small change
here** rather than editing `api.rs` on its own branch.

## Why it waits for all four core units

A bridge over `F107` alone would let the list start earlier, and it was
considered. It is refused because it moves the merge point rather than
removing it: `F113` (the editor) and `F115` (the sync surface) would then
each have to add their own messages to `api.rs`, in parallel, which is
exactly the conflict this unit exists to prevent. One crossing, then five
shell units against fakes, is the cheaper shape. The chain is three deep,
not four, because `F108` and `F109` both follow `F107` and can run beside
each other.

`T026` is the fourth unit and not an afterthought: it is what put a
single entry point in front of all the others.

## The one entry point is `Session`, not `Application`

`T026` put `Session<S, H, C>` in front of `Application`, and that — not
`Application` — is what a binding holds
(`core/doc/architecture/application-api.md`, "The session in front of
the application"):

```yaml
construction:  Session::new(storage, secrets) -> Result<_, EnrolmentError>
               H and C default to NativeHttp and SystemClock, so the
               binding names keepclone-core and nothing behind it
one call:      session.dispatch(command_id: u32, command: Command)
                 -> (Reply, Vec<CoreEvent>)
phases:        NoAccount / Enrolled / Open. A command that does not fit
               the phase is refused before it is attempted — NoAccount,
               AccountNotOpen, AccountAlreadyOpen — so nothing it would
               have written is written
routing:       a shell routes its screens on Phase and nothing else, and
               PhaseChanged carries the new phase so a route change
               costs no round trip
events:        dispatch RETURNS its events. The core holds no sink and
               no thread; putting the events on a StreamSink is the
               binding's half
```

There is no second vocabulary for the time before an account and no
second entry point for a binding to hold. The lifecycle — `ServerInfo`,
`CreateAccount`, `Enrol`, `RestoreKeysAndEnrol`, `Open`, `SignOut`,
`Passphrase`, `SetPassphrase`, `RemovePassphrase`, `RestoreKeys`,
`RecoveryKit`, `ApiKeys`, `MintApiKey`, `RevokeApiKey` — is ordinary
commands on the same `dispatch`.

## What this unit builds

```yaml
core/bindings/flutter/src/api.rs:
  the vocabulary of keepclone_core::application::messages across frb,
  and one dispatch over the Session: plain data in, plain data out, ids
  and never a handle
  an actor thread owning the Session (it is !Send: rusqlite), with a
    current-thread tokio runtime built with enable_all() — sync.md's
    trap: awaiting a pass outside a runtime panics with "there is no
    reactor running"
  one StreamSink<CoreEvent> carrying the events dispatch returned, in
    the order it returned them
  the asynchronous default. Not #[frb(sync)]: 12 µs against 130 µs, both
    far inside a frame, and a blocking call is a channel round trip to
    another thread whose worst case is a frozen frame (U008)
  start() answers a second call by replacing the event sink — without it
    every Dart-only hot restart ends in an unhandled exception
  nothing opaque crosses but the secret type, if that is how the secret
    is kept out of a generated toString(); the Sync bound would refuse a
    Session or a Storage anyway
the generated halves:
  regenerated and committed, on all three sides; flutter_rust_bridge
  pinned without a caret
  freezed in the shell package only — the command set, the reply set and
  the event stream are sum types, which is what freezed is for. The trap
  on core/doc/architecture/bindings.md stands for keepclone_core, whose
  surface is crypto primitives and which must stay generator-free
  cost, measured: +5.6 s on every api.rs change warm, 83 s the first time
mobile/lib/<slice>/core_client.dart:
  the hand-written interface in front of the bindings, and the one Dart
  file that names the generated output directory (see the criterion)
  hand-written fakes beside it, as both sides of this repository do
mobile/test/support/:
  the widget-test harness over the fakes, replacing
  frontend/test/support/test_harness.dart and test_services.dart, which
  pump the real Dart services over an in-memory drift database
mobile/tool/measure/:
  the test root outside test/ that opens the host .so by path, so the
  contract is exercised against the real core with no device
```

## The ports the shell fills: one, not three

The core has three ports, and two of them take the platform's own
implementation through `Session::new`'s defaults — `NativeHttp`
(ADR-0042: the phone's TLS stays in Rust) and `SystemClock` — so the
binding must not name `keepclone-sync` to reach either. One is left:

```yaml
SecureStore:  two named entries, string-valued, asynchronous —
              `keyring` and `device_token`. The core calls out through
              it mid-command: a Start reads both, and the enrolment
              ladder writes, puts back and removes them in an order
              F103's two guarantees depend on
Http:         the core's own (ADR-0042)
Clock:        the core's own (SystemClock)
```

**The Image port is gone and the Lifecycle port never became one.** The
shell measures a picked picture with the platform's decoder, and
`Operation::AttachPicture { bytes, width, height, mime }` carries the
numbers as plain data; `Command::AttachmentBytes { hash }` answers
`Reply::Bytes { bytes }`. The lifecycle is `Command::Lifecycle { event }`
over `Foreground | Background | GoingAway` — a trait for it would have
been a callback into a shell. So **no callback crosses this bridge in
the shell's direction except whatever fills `SecureStore`**, and how
that port is filled is the design point this unit has to settle.

## Two things F103 left for this unit

- **A secret is a `SecretString` field of a `Command` or a `Reply`**, not
  a facade struct any more. `RecoveryKit`, `CreatedAccount` and
  `MintedApiKey` do not cross; what crosses is
  `Command::Enrol { api_key, secret }`,
  `Command::RestoreKeysAndEnrol { api_key }`,
  `Command::SetPassphrase { current, passphrase }`,
  `Command::RemovePassphrase { current }`,
  `Reply::AccountCreated { api_key }`,
  `Reply::RecoveryKit { server_url, api_key, recovery_code }` and
  `Reply::ApiKeyMinted { api_key }`. Its `Debug` redacts, and its
  hand-written `Serialize` emits the plaintext **on purpose** — the wire
  between the core and its shell is the only thing entitled to see one
  (`core/doc/architecture/account.md`). Across `frb` that guarantee is
  handed straight back: the generated Dart class for a variant carrying
  one gets a `toString()` that prints every field.
- `ServerConfig.token` is a `String` with a hand-written `Debug`; it
  redacts but is not zeroized. Making it a `SecretString` is a line of
  work for whichever task next opens that signature, and this is it.

## What the events promise, and what a restart does

```yaml
order, fixed:   ViewChanged → NoteChanged → NoticeRaised → StatusChanged
                the status is the summary of where the account stands
                once everything else has moved, so it is stated after
                what moved and never before it
origin:         Local { command_id } or Remote, so a shell tells its own
                echo from another device's landing without counting the
                commands it has in flight
a second Start: drops every open view, then re-announces — one
                StatusChanged, and one NoticeRaised per copy nobody has
                acknowledged. A shell that restarted knows nothing and
                would otherwise wait for a change to hear anything
Start may be
refused:        an open account's Start seals what an editor holds open,
                and a session that could not be sealed leaves the phase
                where it was. The binding carries that refusal rather
                than assuming Started
```

Offsets and counts are **u32 counts of Unicode scalar values**, `\n`s
included; a `usize` crosses `frb` as a `BigInt`, which is why the
vocabulary holds none. Converting from the platform's UTF-16 offsets is
the shell's half and belongs to `F113`, not here — a shell that gets it
wrong meets `Failure::OffsetOutOfRange` rather than a silent mis-edit.

## Bytes, and the fixtures shared with F099

`Vec<u8>` crosses `frb` as a `Uint8List`: a typed buffer, and fine. It is
not fine everywhere — in a browser worker the same field crosses
`postMessage` as a JSON number array at roughly four times the size.
That is `F099`'s to solve and not this unit's, but the fixtures the two
share must not bake a byte encoding into themselves. **The fixtures hold
the vocabulary's own serde JSON and no encoded bytes**: a picture is
named by a recipe any reader can generate — dimensions, mime, a fill —
and by the address it hashes to, never by an inline base64 or
number-array blob.

## What preparation answered

Five questions were open. Each is answered in `30-plan.md` under
"Open to veto", with the argument and the honest cost; they are defaults
an agent took from the code, not answers the maintainer gave, so each is
cheap to overturn now.

```yaml
how SecureStore is filled:  two frb callbacks over flutter_secure_storage,
  declared fallible so a Dart throw is an error and not a panic, and
  re-installed by start(). The core keeps the ladder's write order, so
  what a crash leaves is what F103's table already names. Handing the
  entries in as data was refused: it strands an account permanently
one Dart class or several: one interface with two members — a stream and
  a send — and the typed surface as hand-written extensions above it.
  The fake implements two members, not seventy
the slice cut:              a `core` slice under mobile/lib/core/, and
  every feature slice reaching it through named ports. The "one file
  names the generated output" half is a gate line, because a foreign
  `package:` prefix is not something `cairn arch check` can resolve
  today — which narrows F100's wording and is called out
keeping the halves honest:  regenerating a second time moves no file,
  as a gate line; frb's content hash is what catches a stale library at
  run time
what carries a secret:      an opaque handle, because frb's freezed
  classes print every field and 2.13 has no attribute that excludes one
```

The one that needed most reading is the first, and it is the one a
veto would cost most: the alternative shapes are a Rust-native keystore
adapter (more code, and no way to exercise an enrolment on the host) and
handing the entries across as data (an account that can be lost for
good).

# Goal

A screen in `mobile/` is written against a Dart interface, tested against
a hand-written fake with no core library present, and runs on a device
against the real core without a line of it changing.

# Acceptance Criteria

- Every command, reply and event `F107`, `F108`, `F109` and `T026` built
  crosses the bridge through one `Session`, and the slice `U008` drove
  end to end runs on a device from `mobile/`: a list from a windowed
  view, a note opened, text typed, and a second device's edit landing in
  the open note with no reopen.
- The hand-written Dart interface exists, with a hand-written fake, and
  **`mobile/`'s widget tests pass with no core library present and no
  `KEEPCLONE_CORE_LIB` set**.
- **Exactly one Dart file names the generated output directory, and it
  exports the generated value classes.** This replaces `F100`'s earlier
  wording "exactly one slice imports `package:keepclone_core`", on
  `U008`'s amendment: the generated classes are the interface's
  vocabulary and are reached everywhere; what must be reached in one
  place is `RustLib`, `ExternalLibrary` and the generated free functions.
  A criterion that forbade generated types outside one slice would force
  a second set of models with a converter between them — the mapping
  layer the typed bridge exists to remove.
- `cairn arch check` enforces that rule from `mobile/doc/slices/`.
- `flutter_rust_bridge` is pinned without a caret on all three sides, and
  both generated halves are committed.
- A field renamed in Rust is a Dart analyzer error naming every call
  site, checked once and written down.
- **Nothing on the Dart side and nothing in the binding logs, prints,
  `toString()`s or JSON-dumps a `Command` or a `Reply` that carries a
  secret** — and that holds structurally rather than by habit: the
  plaintext is not reachable from a generated `toString()`, and reaching
  it at all is one named call a reviewer can find. A test pins both
  halves — what the generated value renders as, and the hand-written
  Dart around it.
- The event order `ViewChanged → NoteChanged → NoticeRaised →
  StatusChanged` survives the crossing, a second `Start` re-announces
  the status and every unacknowledged notice, and a refused `Start`
  reaches Dart as a refusal rather than being swallowed.
- `SecureStore` is filled, and what a crash, an exit or a hot restart
  during an enrolment can leave on the device is named and tested.
- `cargo test` green; `cd mobile && fvm flutter analyze` clean and
  `fvm flutter test` green; `mobile/tool/measure/` runs against a release
  `.so` and reports the keystroke cost.
- `core/doc/architecture/bindings.md` says the actor thread owns the
  runtime, that `start()` is idempotent, and that this file is a serial
  merge point; `doc/toolbox.md` has a row for the generate step.

# Evidence

- `doc/design-notes/2026-09-20-working-over-the-bridge.md` — the whole
  page, and "Where the cost is real" in particular
- `U008`'s `50-result.md`; `U010`'s, for what the same shape costs a
  worker and why nothing opaque may cross
- `F103`'s `50-result.md`, follow-ups "the bindings do not expose any of
  this" and "a binding must not print these types"
- `T026`'s `50-result.md` — the session, its phases and its one dispatch
- `core/doc/architecture/application-api.md`, `account.md`,
  `bindings.md`, and `sync.md`'s runtime trap
- ADR-0042 r3 — a Dart callback that cannot answer becomes a panic
- `frontend/test/support/` — the harness this replaces
