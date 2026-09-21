# Plan — F110

# Open to veto

Read this first. Everything below assumes these answers; each is one the
maintainer can overturn cheaply now and expensively later.

## 1. `SecureStore` is filled from Dart, through two frb callbacks

**The situation, from the user's side.** Two secrets live on the phone:
the keyring that opens every note, and the device token that
authorizes it. A person enrols, and somewhere in the middle of that the
app is killed — the phone rings, Android reclaims the process, the
battery goes. The question is what they find when they open the app
again: their account, or a account whose keys nobody on earth holds.
`F103`'s ladder already answers that, and it answers it by writing the
keyring **into the keychain before the server is told about it** and the
token **last of all**. The order is the guarantee.

```text
SD  one enrolment, and where the two secrets are written
    (║ = a thread boundary; ▲ = a point the process can die)

 Dart isolate              ║ actor thread (owns Session)   ║ server
 ──────────────────────────╫───────────────────────────────╫──────────
 send(Enrol{key,secret}) ──╫─▶ dispatch(id, Enrol)         ║
                           ║    │ Enrolment::adopt         ║
   flutter_secure_storage  ║    │                          ║
     .write('keyring') ◀───╫────┤ hold(keyring)         ▲  ║
     answer ───────────────╫───▶│                          ║
                           ║    │ POST key-material ───────╫─▶ ▲
                           ║    │                   ◀──────╫── 204
     .write('keyring') ◀───╫────┤ bind: keyring            ║
                           ║    │       tables          ▲  ║
     .write('token')   ◀───╫────┤       token, LAST     ▲  ║
                           ║    ▼                          ║
   Reply.Enrolled ◀────────╫─── (Reply, [PhaseChanged])    ║

 every ▲ is a failure point F103's table already names, because the
 write has landed or not landed by the time the next step runs
```

**The options, and what each does to that picture.**

```yaml
(a) two Dart callbacks behind the trait, the actor thread awaiting them
    flutter_secure_storage fills them; the core still decides the order
    for:  the write happens where the ladder puts it, so every ▲ above
          leaves exactly the state F103's table already describes
    for:  the host's tool/measure and every widget test fill the same
          port with a Dart fake — enrolment is exercisable with no
          keystore and no device
    for:  flutter_secure_storage IS the Kotlin component option (b)
          would have to write, already written, already ADR-0008's pick
          and already F111's plan
    cost: frb has no timeout and no cancellation on a Dart callback
          (verified in flutter_rust_bridge 2.13's DartFnHandler: a
          callback that never answers leaves the Rust future pending
          for ever). A dead isolate therefore wedges the actor thread —
          in a process that is already going away
    cost: ADR-0042 r3's panic. Avoided by declaring the callback as
          DartFnFuture<Result<T, E>>, which frb treats as fallible; the
          `expect("Dart throws exception but Rust side assume it is not
          failable")` is only generated for the infallible form
    cost: a hot restart leaves the old isolate's closures dead, so
          start() has to re-install them as well as the sink

(b) a Rust-native Android Keystore adapter over JNI in the binding
    for:  no Dart in the path at all; no isolate to die
    cost: androidx.security.crypto is deprecated, so this is hand-written
          AES-GCM-over-Keystore file wrapping in the binding crate — new
          crypto outside keepclone-crypto, on the one path `cargo clippy
          --all-targets` does not compile (bindings.md)
    cost: a second adapter for the host, or tool/measure cannot enrol at
          all, and a third for iOS in F037
    cost: it writes, badly, the component flutter_secure_storage already
          is

(c) the shell reads both entries up front and the core answers
    "store this / remove this" in its replies
    against: FATAL. Enrolment::adopt writes the keyring, THEN uploads the
          material, and put_back restores the previous pair when the
          server refuses. Deferring the write to after the reply means a
          process killed between the upload and the Dart-side write
          leaves the server holding key material whose keyring no device
          has — the account is gone, permanently. That is precisely the
          `no stranded account` guarantee account.md names. Taking (c)
          means rewriting F103's ladder as a state machine the shell
          drives, which is a different task and a worse API
```

**Taken: (a), as a default, and it is vetoable.** The deciding facts are
that the failure picture is unchanged from F103's — the core still owns
the order — and that (b) re-writes a component the project already
depends on. (b) becomes right if the wedged-actor case is ever seen
outside a dying process, or if iOS makes a Rust Keychain adapter
attractive anyway; nothing has to be undone to move, because the port is
the same trait either way.

Two properties come with it, both of which the plan tests:
- the Dart adapter **never throws**: it catches everything and races each
  platform call against a timeout, answering `Unavailable` — so
  `Failure::SecureStoreUnavailable` reaches the screen rather than a
  panic reaching the log;
- `start()` re-installs the closures beside the sink, so a hot restart
  does not leave the core holding a handle to a dead isolate.

## 2. `api.rs` grows six functions, not ninety

`flutter_rust_bridge` 2.13's `rust_input` takes a comma-separated list of
**namespace prefixes, including other crates'**, and every item from a
non-self crate is treated as mirrored without an attribute on it
(`rust_path_parser.rs`, `item_struct_or_enum.rs`). `application::messages`
is a `pub mod` inside a `pub mod`, every type in it is `pub` and none is
generic, so the whole vocabulary can be scanned where it is. The
alternative — re-declaring `Command` and `Reply` in the binding with
`From` impls, as `U008` did for its DTOs — is roughly 900 hand-written
lines whose only job is to be kept in sync by hand.

So: `rust_input: crate::api, keepclone_core::application::messages`, and
one `dispatch` rather than a free function per command. `U008` measured
free functions and `U010` used a single dispatch; with ~70 commands the
dispatch keeps `api.rs`, both generated halves and the Dart interface
smallest, and it makes "a new message is a small change in F110's files"
**zero lines in `api.rs`** — a variant in `keepclone-core`, a
regeneration, and one hand-written Dart extension method. The file stays
a serial merge point all the same, because the 5 500 committed generated
lines are what conflicts.

## 3. A secret is an opaque handle in Dart, not a String

frb generates no `toString()` for a plain struct, but an enum with data
becomes a `freezed` class **and freezed prints every field**. `Command`
and `Reply` are enums with data. So a `SecretString` that arrived in Dart
as a `String` would be printed by `Command_Enrol(...).toString()`, and
2.13 offers no attribute that excludes a field from it.

`SecretString` lives in `keepclone_core::secret`, a **private** module
outside the scanned prefix, so frb never sees its shape and maps it to an
opaque handle — a Dart class with no fields and nothing to print. Two
named functions in `api.rs` are the only crossings, and they are what a
reviewer greps for. **This rests on frb's fallback for an unscanned path,
which is a silent default**, so it is written down as a trap on
`bindings.md` and pinned by a test rather than left to be rediscovered.

## 4. The Dart seam is one interface with two members, and typed sugar above it

```dart
abstract interface class CoreClient {
  Stream<CoreEvent> get events;
  Sent send(Command command);
}
```

The fake implements two members, not seventy — which is what makes five
parallel screen units pleasant. Everything typed lives in
**extensions** over that interface, hand-written in F110's files, so the
fake gets them for free and cannot drift from the bridge. This answers
the description's first open question: one interface, several extension
files by subject.

## 5. A refused command throws `CoreRefused(Failure)` from the sugar

The extension methods answer the value and throw a typed
`CoreRefused` carrying the generated `Failure`; a screen that branches on
a particular refusal writes `on CoreRefused catch (e) { switch (e.failure)
{...} }`, which F111's ladder needs and nothing else does. A caller that
wants the raw reply uses `send` and pattern-matches it. The alternative —
every method answering a sealed `Ok | Refused` — makes every happy path
two lines to buy exhaustiveness a `switch` inside the catch already has.

## 6. `FakeCoreClient` lives in `mobile/test/support/`, not in the test file

`mobile/CLAUDE.md` says fakes go in the file that uses them. This is the
deliberate exception and the only one: five units share this seam, and a
fake copied five times is five fakes that disagree. The plan adds one
sentence to `mobile/CLAUDE.md` saying so.

## 7. The shared fixture is the vocabulary's own serde JSON, replayed in Rust

One golden-path scenario at `core/crates/keepclone-core/fixtures/`, in the
same shape `crates/keepclone-crypto/vectors/` already sets: a language-
neutral file, read by a Rust test that replays it through a real
`Session` and by `FakeCoreClient` on the Dart side. The Rust replay is
what keeps the fake honest — a fake that answers the fixture answers what
the core answers. **No encoded bytes in it**: a picture is a recipe
(dimensions, mime, a fill) and the address it hashes to, because `F099`
carries the same file across `postMessage` as serde JSON, where a
`Vec<u8>` is a number array at about four times the size. (Across frb
itself a `Vec<u8>` is a real `Uint8List` and costs nothing — the
constraint is the fixture format's, not the bridge's.)

## 8. `mobile/doc/slices/` gains a `core` slice, and the one-file rule is a grep

`cairn arch check` builds each registry's `package:` prefixes from that
registry's **own** source roots, and `mobile/packages/keepclone_core/lib`
belongs to the core's registry — so an import of `package:keepclone_core`
from `mobile/lib` resolves to nothing and the check cannot see it
(`mobile/doc/slices/README.md` says so in as many words). What the check
*can* enforce is the half that matters more: every feature slice reaches
the core only through `mobile/lib/core/`'s named ports. The one-file rule
is a gate line matching import statements at the start of a line.

**This narrows `F100`'s criterion "enforced by `cairn arch check`" and
the maintainer should know it.** A follow-up for cairn — let a registry
declare a foreign `package:` prefix and the one file allowed to name it —
is listed at the end.

## 9. Two devices are proven on the host, and the emulator proves the packed library

`start()` is a process-global `OnceLock`, so one process holds one
session and `tool/measure` cannot be two devices. The second device is a
Rust helper against the same stack; `tool/measure` is device A over the
real bridge. The emulator's job is narrower and is the one thing no host
run can do: that the release `.so` Gradle packed answers real commands.

## 10. Four new pub dependencies, and what each buys

```yaml
flutter_secure_storage:  fills SecureStore (ADR-0008). Costs a platform
                         channel on the store path; frontend/ already
                         depends on it and F111 already plans it
path_provider:           the database file's directory. Costs nothing;
                         frontend/ already depends on it
freezed_annotation:      required — frb emits @freezed for every enum
  + freezed, build_runner  with data, and the vocabulary is enums with
                         data. Costs +5.6 s on every regeneration warm,
                         83 s the first time (U008)
```

`flutter_bloc` and `provider` are **not** added here: F110 builds no
screen, and the unit that needs state management brings it.

---

# Analysis

## What is there today

```yaml
core/bindings/flutter/src/api.rs (335 lines):
  version(), the aead-1 primitives one by one, and #[frb(opaque)]
  Storage wrapping Mutex<Option<keepclone_core::Storage>>. Four error
  types, each a struct with a plain `kind` enum and a message, written
  that way because frb demands freezed for an enum with data and the
  package must stay generator-free
core/bindings/flutter/src/android.rs:
  the JNI entry point handing rustls-platform-verifier a JNIEnv and the
  app Context (ADR-0042, F106). Compiled only by the cargo ndk line
mobile/:
  one screen showing version(); mobile/test/ one widget test with the
  answer injected; mobile/tool/measure/ one test opening the host .so
  by path; mobile/doc/slices/ one slice, `app`
core/crates/keepclone-core/src/application/:
  messages.rs — Command (~70 variants), Operation (~24), Reply (~40),
  Failure (~45), CoreEvent (5), and the data: Card, Note, Line, Span,
  Status, Schedule, Settings, Label, Device, HeldRow, QuarantinedRow,
  Notice, ApiKey, ServerDescription, Phase, Origin. Every count and
  offset u32; no usize; no cfg; imports no document type
  session.rs — Session<S, H, C>, three phases, one async dispatch
  (command_id, command) -> (Reply, Vec<CoreEvent>)
```

## The four facts the crossing has to respect

```yaml
!Send:        Session holds rusqlite through Storage, and an opaque
              crossing frb needs Send + Sync + 'static anyway. So the
              session lives on one thread and only data crosses
no reactor:   sync.md's trap — awaiting a pass outside a tokio runtime
              panics. The thread that owns the session owns a
              current-thread runtime built with enable_all()
events return, they do not stream: dispatch hands back Vec<CoreEvent>.
              The core holds no sink. Putting them on a StreamSink in
              the order returned is the binding's whole job here
the generator expands the whole crate: `generate` runs `cargo expand
              --lib` per crate named in rust_input and parses it with
              syn. Adding keepclone_core to rust_input adds one more
              expansion per run. No `pin!` appears in any lib source, so
              the U008 trap does not fire — but the cost is real
```

## What `U008` settled and what it did not

Settled: the asynchronous default (the bridge is ~130 µs asynchronous
against ~12 µs blocking, both far inside a frame, and a blocking call is
a channel round trip whose worst case is a frozen frame); freezed in the
shell package; the actor thread owning the runtime; `start()` idempotent;
one file naming the generated output. Not settled, and settled here: the
error type the real API answers with (it is `Reply::Refused`, and the
binding adds only `CoreUnavailable` for "the actor is not there"); how
two devices are driven; the command id.

---

# Implementation Strategy

## The Rust surface

```rust
// core/bindings/flutter/src/api.rs — the whole of what is added
pub fn start(
    sink: StreamSink<CoreEvent>,
    database_path: String,
    read: impl Fn(String)
        -> DartFnFuture<Result<Option<String>, ShellStoreError>>
        + Send + Sync + 'static,
    write: impl Fn(String, String)
        -> DartFnFuture<Result<(), ShellStoreError>>
        + Send + Sync + 'static,
    remove: impl Fn(String)
        -> DartFnFuture<Result<(), ShellStoreError>>
        + Send + Sync + 'static,
) -> Result<(), CoreUnavailable>;

pub fn dispatch(command_id: u32, command: Command)
    -> Result<Reply, CoreUnavailable>;

pub fn secret_from_text(text: String) -> SecretString;   // opaque out
pub fn reveal_secret(secret: &SecretString) -> String;   // the one way back

pub struct ShellStoreError { pub unavailable: bool, pub message: String }
pub struct CoreUnavailable { pub kind: CoreUnavailableKind, pub message: String }
pub enum CoreUnavailableKind { NotStarted, CannotOpen, Stopped }
```

`DartFnFuture` is written bare and imported by name — written as a
fully-qualified path the generator silently omits the whole function
(`bindings.md`). `CoreUnavailable` is a struct with a plain `kind`
because that is the convention the four existing error types set and it
needs no freezed.

```rust
// core/bindings/flutter/src/actor.rs
static COMMANDS: OnceLock<Mutex<Sender<Envelope>>> = OnceLock::new();

enum Envelope {
    Dispatch { command_id: u32, command: Command,
               answer: Sender<Result<Reply, CoreUnavailable>> },
    Restart  { sink: StreamSink<CoreEvent>, calls: DartCalls },
}
```

The thread builds the runtime, opens `Storage`, constructs
`Session::new(storage, secrets)` — `H` and `C` take their defaults, so
the crate names `keepclone-core` and nothing behind it — and then, per
command: `block_on(session.dispatch(id, command))`, **the events onto the
sink in the order returned, then the reply down the answer channel**.
Two channels cannot be ordered against each other, which is exactly why
the command id exists.

`ShellSecrets` implements `SecureStore` over
`Arc<Mutex<DartCalls>>`, so a second `start()` swaps the closures without
changing `S`. It also **drops the previous sink**, which is how a stream
is closed in 2.13 — there is no `close()`, only `Drop`.

## The Dart surface

```dart
// mobile/lib/core/core_bindings.dart — the ONE file naming the package
export 'package:keepclone_core/keepclone_core.dart';

// mobile/lib/core/core_client.dart — the seam a fake implements
abstract interface class CoreClient {
  Stream<CoreEvent> get events;
  Sent send(Command command);
}

/// The id this command's events will carry, readable before the reply
/// lands — an event can reach the stream first.
final class Sent {
  const Sent(this.commandId, this.reply);
  final int commandId;
  final Future<Reply> reply;
}

// mobile/lib/core/core_commands.dart (+ _notes, _editor, _sync, _account)
extension Views on CoreClient {
  Future<String> openView(ViewSort sort, ViewFilter filter);
  Future<void> closeView(String viewId);
  Future<(int count, int pinned)> viewCount(String viewId);
  Future<List<Card>> viewWindow(String viewId, int offset, int count);
}
extension Editing on CoreClient {
  Future<Note> note(String noteId);
  Future<Edited> edit(String noteId, Operation operation);
  Future<int> holdCaret(String noteId, int at);
  ...
}
extension Account on CoreClient {
  Future<Phase> phase();
  Future<ServerDescription> serverInfo(String baseUrl);
  Future<Enrolled> enrol(String baseUrl, Secret apiKey, Secret? secret);
  ...
}

// mobile/lib/core/core_refused.dart
final class CoreRefused implements Exception { final Failure failure; }
```

`BridgeCoreClient` mints the id (`int _next`), calls
`bindings.dispatch`, and exposes the sink's stream as a broadcast stream.
`FakeCoreClient` in `mobile/test/support/` records what was sent, answers
from a script or from the golden-path fixture, and raises events through
a controller.

## What is rejected, and why

```yaml
a free function per command (U008's shape):
  ~70 functions, ~420 lines of unwrapping in api.rs, ~70 entry points in
  both generated halves, and an api.rs edit for every later message
re-declaring Command and Reply in the binding:
  ~900 lines kept in sync by hand. Only needed if third-party scanning
  does not round-trip — the fallback the plan names, not the first choice
crossing the vocabulary as a JSON string:
  it is what the worker does and it works, and it throws away the one
  property the typed bridge exists for: a Rust rename becomes a Dart
  analyzer error naming every call site
#[frb(sync)]:
  refused by F100's gate. 12 µs against 130 µs, both far inside a frame,
  and the saving is a channel round trip to a thread that may be waiting
  on a database
a second set of Dart models:
  the mapping layer the typed bridge removes; F100's amended criterion
  exists to prevent exactly this
```

## The three permanent breaks, settled here

Not risks. Each is a claim the executor has to make true and prove.

```yaml
secrets stranded or duplicated by a crash mid-enrolment:
  claim — the store write happens where F103's ladder puts it, so what a
  killed process leaves is one of the five rows account.md's table
  already names, and nothing else. The Dart adapter answering
  Unavailable rather than throwing is what keeps that true when the
  keychain refuses; a refusal at each of the ladder's write points
  leaves the device in a state a second enrolment converges from
a stale .so silently answering:
  claim — a library older than the api.rs on the branch stops the app
  with frb's content-hash message rather than answering, and jniLibs/ is
  the place that goes stale (mobile/doc/architecture/android-build.md).
  Proven once on the emulator by hot-restarting after a Rust change
an event stream that dies on a hot restart:
  claim — after a second start() the shell receives events again, the
  old stream is closed rather than leaked, and no unhandled exception is
  raised. It is what a Dart-only iteration does every time, and U008
  found it is not obvious from a phone
```

---

# Files to Modify

```yaml
core/bindings/flutter/Cargo.toml:
  tokio (rt, time, net) — the current-thread runtime the pass needs
core/bindings/flutter/src/lib.rs:        declare mod actor
core/bindings/flutter/src/api.rs:        the six functions above
core/bindings/flutter/src/actor.rs:      new — thread, runtime, mailbox
core/bindings/flutter/src/secrets.rs:    new — ShellSecrets: SecureStore
core/bindings/flutter/src/frb_generated.rs:  regenerated, committed
mobile/packages/keepclone_core/flutter_rust_bridge.yaml:
  rust_input gains keepclone_core::application::messages
mobile/packages/keepclone_core/lib/src/rust/**:  regenerated, committed
mobile/packages/keepclone_core/pubspec.yaml:     freezed_annotation etc.

mobile/pubspec.yaml:                     the four dependencies above
mobile/lib/core/core_bindings.dart:      new — the one file
mobile/lib/core/core_client.dart:        new — the interface and Sent
mobile/lib/core/bridge_core_client.dart: new
mobile/lib/core/core_commands*.dart:     new — the typed extensions
mobile/lib/core/core_refused.dart:       new
mobile/lib/core/secure_store_adapter.dart: new — never throws, times out
mobile/lib/core/core_secrets.dart:       new — secretOf / revealSecret
mobile/lib/main.dart:                    start() at the composition root
mobile/test/support/fake_core_client.dart:  new
mobile/test/support/core_harness.dart:      new
mobile/test/core/**:                     the adapter, the fake, toString
mobile/tool/measure/**:                  the slice against the real .so
mobile/doc/slices/core/{meta.yml,core.md}:  new slice
mobile/doc/slices/app/meta.yml:          owns narrowed
mobile/doc/slices/README.md:             the table and the one-file rule
mobile/doc/architecture.md:              how the shell reaches the core
mobile/CLAUDE.md:                        the one shared-fake exception

core/crates/keepclone-core/fixtures/golden-path.json:  new
core/crates/keepclone-core/tests/golden_path.rs:       new — the replay
core/crates/keepclone-core/src/account.rs:  ServerConfig.token ->
                                            SecretString (F103 follow-up)
core/doc/architecture/bindings.md:       the new traps
core/doc/architecture/application-api.md: a pointer to the binding's half
core/doc/slices/bindings-flutter/*:      the crate's new modules
doc/toolbox.md:                          rows that changed or are new
```

---

# Task Checklist

Three phases. Each ends green and hands over in `40-log.md`; the task is
too big for one executor and the phases are cut so a handover is a
merge-free boundary.

## Phase 1 — the crossing and the actor (Rust)

1. [x] Baseline: run the whole host gate before the first edit and record it.
2. [x] **Prove the two frb questions before building on them**, smallest
   possible change first: that `keepclone_core::application::messages` in
   `rust_input` generates Dart sum types for `Command` and `Reply`
   (not opaque handles), and that a `SecretString` field inside a
   mirrored variant round-trips as an opaque with no plaintext in the
   generated Dart. If either fails, stop and take the named fallback
   (re-declare `Command` and `Reply` in `api.rs` with `From` impls) —
   the Dart surface and every later phase are unchanged by that choice.
3. [x] `actor.rs`: the thread, the current-thread runtime with `enable_all()`,
   the mailbox, events-then-reply, a second `start()` replacing sink and
   closures and dropping the old sink.
4. [x] `secrets.rs`: `ShellSecrets` over the three Dart closures, each
   declared fallible so a Dart throw is an `Err` and not a panic.
5. [x] `api.rs`: the six functions. Nothing opaque but `SecretString`.
6. [x] `ServerConfig.token` becomes a `SecretString`; fix the call sites.
7. [x] Regenerate; commit both halves; prove a second regeneration moves
   nothing.
8. [x] Green: the host gate's Rust half.

## Phase 2 — the seam (Dart)

9. [x] `core_bindings.dart`, `core_client.dart`, `Sent`, `CoreRefused`,
   `BridgeCoreClient`, the typed extensions by subject.
10. [x] `secure_store_adapter.dart` over `flutter_secure_storage`: catches
    everything, times out, answers `unavailable`. Its unit tests pin that
    a throwing store and a hanging store both become an answer.
11. [x] `core_secrets.dart`, and the test pinning that neither a `Command`
    nor a `Reply` carrying a secret renders its plaintext.
12. [x] `FakeCoreClient` and the harness in `mobile/test/support/`.
13. [~] The `core` slice in `mobile/doc/slices/`, `app` narrowed, the README
    and `mobile/doc/architecture.md` brought true.
14. [x] `main.dart` calls `start()` with the adapter and the database path,
    then `Command::Start`, and routes on `Phase`. No screen beyond what
    proves the bridge.
15. [x] Green: the host gate's Dart half, with no core library present.

## Phase 3 — the fixture, the real core, the phone

16. `core/crates/keepclone-core/fixtures/golden-path.json`, and the Rust
    test that replays it through a real `Session` and asserts what the
    file claims.
17. `FakeCoreClient` reads the same file; the harness pumps a probe
    screen over it.
18. `mobile/tool/measure/`: device A over the real bridge against the
    running stack — enrol, a windowed list, a note opened, a keystroke,
    a pass — and the keystroke cost on a **release** `.so`, reported.
    A Rust helper is device B; the claim is that its edit reaches the
    open note through one `NoteChanged { Remote }` and no reopen.
19. `start()` called twice in `tool/measure`: events still arrive, the
    old stream is closed, nothing throws.
20. The cross build, the APK, the emulator: `ServerInfo` and `Phase`
    against `http://10.0.2.2:8080` answer from the packed release
    library, and a stale `jniLibs` stops the app with the content-hash
    message.
21. Docs: the traps on `bindings.md` (third-party scanning and the
    opaque secret; the actor thread owning the runtime; `start()`
    idempotent; this file as a serial merge point), `doc/toolbox.md`'s
    rows, `core/doc/slices/bindings-flutter/`.
22. Green: the whole gate.

---

# Boundaries

- **`core/crates/keepclone-core/src/application/**` is read-only.** The
  vocabulary, the session, the phases, the event order and the refusals
  are `F107`/`F108`/`F109`/`T026`'s and are at review or done. If the
  bridge exposes a real defect in them — a type frb cannot carry, a
  refusal the binding cannot express — **stop and report**; do not
  reshape the vocabulary to make the crossing easier.
- **Two enumerated exceptions inside `keepclone-core`**, and no others:
  `ServerConfig.token` becomes a `SecretString` (`F103`'s named
  follow-up, and this is the task that opens the signature), and the new
  `fixtures/` directory with the test that replays it. Neither changes
  behaviour.
- **`SecretString`'s shape does not change.** Making its field public
  would make it mirrorable and would also delete the one property it
  exists for: that `reveal()` is the line a reviewer finds.
- **No screen beyond what proves the bridge.** The list, the editor, the
  sync surface, the account screens and the picture grid are `F111`
  through `F116`. `main.dart` may route on `Phase` and draw a probe.
- **Not here:** the UTF-16 ↔ scalar mapping (`F113`), measuring a picked
  picture (`F116`), R8 (`T025`), `flutter_bloc`, `provider`, a router, a
  `linux/` runner, an `ios/` directory.
- **`frontend/` is not edited**, and nothing is imported from it.
- **`mobile/packages/keepclone_core/lib/src/rust/` is never hand-edited**
  — a Dart-side rename there is silently reverted by the next
  `generate`.
- **`#[frb(sync)]` is not taken** on any function.
- **F110 is serial.** Nothing else touches `api.rs` or either generated
  half while it runs; the branch is cut from `main`'s sha with
  `git switch -c feat/F110-<slug> <sha>`, squashes name that sha and
  never `main`, and the result is **one** commit with `Closes F110`,
  proposed and never pushed.
- **The executor's worktree is not beside the store.** Every `roady`
  read takes `--roadmap {keepclone}/roadmap`; no
  status-writing `roady` command is run and nothing is committed in the
  store. A refused `git` or `docker` command is reported, not worked
  around. The fvm guard admits `cd mobile && fvm …` because the
  session's cwd is the worktree.
- **Disk.** The worktree builds its own `core/target`: ~12-17 GB for a
  host debug plus release build, and `cargo ndk` adds two Android ABIs
  into the same directory (~1 GB release, far more if anyone builds
  debug), and `mobile/build/` another 1-2 GB for the APK. Build the host
  library **debug** for the analyzer and test loops and **release** only
  for `tool/measure` and the APK; do not build the workspace in release.
  Report rather than delete if the disk is tight.

---

# Definition of done

Every line is runnable. `[host]` needs only this machine; `[.so]` needs
the host library built; `[stack]` needs the machine-wide stack up;
`[emulator]` needs a running AVD. The executor establishes the baseline
before the first edit.

```sh
# --- the core and the binding ------------------------------- [host]
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && ANDROID_NDK_HOME=<ndk> \
  cargo ndk -t x86_64 clippy -p keepclone-flutter -- -D warnings
cd core && cargo test                      # incl. the golden-path replay
cd core && cargo build -p keepclone-flutter

# regenerating moves nothing ---------------------------------- [host]
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate \
  && git -C ../../.. status --porcelain core/bindings/flutter mobile/packages \
     | grep -v '^??' | wc -l                                  # 0

# the binding package's own suite still passes ---------------- [.so]
cd mobile/packages/keepclone_core && fvm flutter analyze
cd mobile/packages/keepclone_core && fvm flutter test

# the shell, with NO core library present --------------------- [host]
cd mobile && fvm flutter analyze                              # no issues
cd mobile && fvm dart format --output=none --set-exit-if-changed .
env -u KEEPCLONE_CORE_LIB sh -c 'cd mobile && fvm flutter test'

# the one file, and the two named secret crossings ------------ [host]
grep -rn "^import 'package:keepclone_core" mobile/lib | wc -l  # 1
grep -rn "^import 'package:keepclone_core" mobile/test mobile/tool | wc -l  # 0
grep -rln "revealSecret\|secretFromText" mobile/lib | wc -l    # 1
grep -rn "frb(sync)" core/bindings/flutter/src | wc -l         # 0

# the registry ------------------------------------------------ [host]
cairn arch check                                               # clean

# the real core, on the host ---------------------------- [.so][stack]
cd core && cargo build --release -p keepclone-flutter
cd mobile && KEEPCLONE_CORE_LIB=../core/target/release/libkeepclone_flutter.so \
  fvm flutter test tool/measure
```

Three claims the gate carries that no one-liner settles, each proven by a
check written in the phase that owns it:

```yaml
[.so][stack]  the U008 slice runs over the real bridge: enrol, a windowed
              list, a note opened, a keystroke, a pass — and a second
              device's edit reaching the open note as one
              NoteChanged { Remote }, with no reopen
[.so]         a second start() re-subscribes: events arrive again, the
              previous stream is closed, nothing throws
[.so]         the keystroke's cost against a RELEASE library is measured
              and written down, with the build named (a debug library is
              ten times slower and no number may be quoted from one)
[emulator]    ServerInfo and Phase answer from the packed release library
              against http://10.0.2.2:8080, and jniLibs/ older than the
              branch's api.rs stops the app with frb's content-hash
              message rather than answering
[emulator]    a Dart-only hot restart leaves the app drawing live state
              and raises no unhandled exception
[host]        no Command or Reply carrying a secret renders its plaintext
              — pinned as a test, on both the generated value and the
              hand-written Dart around it
[host]        a field renamed in Rust is a Dart analyzer error naming
              every call site; done once, and the output written into
              core/doc/architecture/bindings.md
```

---

# Risks

```yaml
third-party scanning does not round-trip:
  frb 2.13 treats a foreign crate's items as mirrored automatically, and
  every type in application::messages is pub, non-generic and inside a
  pub module chain — but no test in the registry copy exercises a
  mirrored enum-with-data carrying an opaque field. Phase 1 step 2 is
  the cheapest place to find out. Shows as: the generated Dart class for
  Command being a handle rather than a sum type, or the generated Rust
  failing to construct it. Fallback named, and it costs ~900 lines, not
  the design.

the secret's opaque mapping is a silent default:
  it follows from SecretString living outside the scanned prefix, not
  from an attribute. A later widening of rust_input would turn it into a
  printable String with nothing failing. Mitigated by the trap on
  bindings.md and by the toString test, which is what would fail.

a Dart callback that never answers wedges the actor thread:
  frb 2.13 has no timeout and no cancellation on the Rust side. The
  timeout is therefore the Dart adapter's, which covers a hung platform
  channel; a dead isolate is not covered and is a process that is going
  away. Shows as: a command that never completes after the app was
  backgrounded hard.

DartOpaque thread affinity:
  frb panics if a DartOpaque is touched off its creation thread. The
  callback handles are invoked from the actor thread by design, so this
  should not fire — phase 1 step 2 is where it would.

generate gets slower:
  one more `cargo expand --lib` per run, over keepclone-core. U008
  measured 14.9 s without freezed and 20.5 s with it, warm; expect more.
  It is paid once per api.rs or vocabulary change and by nobody else,
  because both halves are committed.

the emulator, the stack and the NDK are three environments:
  any of them missing turns a gate line into a judgement call. Report a
  line that cannot be run rather than reading its verdict.
```

---

# Sentences in other tasks that this settles

Listed, not edited — `F111` through `F116` are other tasks' files.

```yaml
F111:  "the first call after enrolment is bootstrap()" — it is
       Command::Open { app_version }, answered by Reply::Opened
       { bootstrap }
F111:  "No Dart file in mobile/ holds a key" — the SecureStore adapter
       passes the keyring document through as an opaque string it never
       parses. Worth one clause saying so
F113:  "note_anchor / note_resolve" — they are Command::HoldCaret and
       Command::ResolveCaret, answered by CaretHeld / CaretAt
F115:  "the observer that fills F109's Lifecycle port" — there is no
       Lifecycle port; it is Command::Lifecycle { event }
F115:  "whether the shell feeds connectivity at all" — F109 answered no;
       Status.is_offline is derived from the pass
F116:  "attach_picture(...) -> AttachmentRef",
       "attachment_bytes(address) -> Vec<u8>",
       "remove_attachment(...) -> Edit",
       "transfer_pass() -> TransferOutcome",
       "retry_refused_attachments()",
       "attachments_not_on_device() -> usize"
       — they are Operation::AttachPicture { bytes, width, height, mime },
       Command::AttachmentBytes { hash } -> Reply::Bytes,
       Operation::RemoveAttachment { hash }, Command::TransferPass ->
       Reply::TransferFinished, and Status.attachments_not_on_device
       (u32). There is no retry_refused_attachments command
F112:  "whether per-device preferences are read from the core" — F109
       answered: DeviceSettings carries note_sort and nothing else
```

# Candidate follow-ups

```yaml
cairn:  let a registry declare a foreign `package:` prefix and the one
        file allowed to name it, so F100's criterion is enforced by the
        check rather than by a grep
mobile: an i64 field crosses as PlatformInt64 — int on native, BigInt on
        web. Status.last_synced_at and the whole Schedule are i64, so
        the shell needs one place that converts. A line, not a task,
        unless the web shell shares Dart
core:   back-pressure on the event stream during a large pull is still
        unmeasured (U008's open item); coalescing in the core is the
        obvious answer and nothing proves it
mobile: a view's lifetime across a hot restart — a second Start drops
        every view, so the shell has to reopen the ones its screens hold
```
