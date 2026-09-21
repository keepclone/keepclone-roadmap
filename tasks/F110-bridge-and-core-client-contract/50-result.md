# Result — F110

## Commit

```text
feat(mobile): let a screen speak to the core, and a test fake it

The application API crossed no binding: nothing of F107, F108, F109 or
T026 reached a shell, and there was no Dart interface a screen could be
written against or a test could replace. A screen could not be started.

The whole command vocabulary now crosses flutter_rust_bridge as sum
types generated from one source, over one dispatch and one event
stream. An actor thread owns the Session, which is !Send, and the
current-thread runtime a pass needs; start() re-subscribes rather than
refusing, because a hot restart makes that call every time. The shell's
side is one interface with two members — a stream and a send — and
every typed call is an extension over it, so a hand-written fake
implements two members and cannot drift from the bridge.

A secret crosses as an opaque handle. freezed prints every field of a
variant it generates and 2.13 has no attribute that excludes one, so a
plaintext String there would be printed by toString(); the handle has
nothing to print, and the two named crossings are what a reviewer
greps for.

One golden path lives in the core's own fixtures, replayed through a
real Session by a Rust test and answered to a widget test by the fake,
so the fake says what the core says.

Closes F110, Closes B039
```

## Summary

Unit 4 of `F100`, and the contract the five shell units rest on. Three
phases over three executors; this file describes the end state.

**Where a reviewer should look first.** `core/bindings/flutter/src/api.rs`
is the whole Rust surface and is small — six functions. `mobile/lib/core/`
is the whole Dart surface. Everything else is generated, a test, or a
page saying why.

**What is not here:** no screen. `main.dart` routes on `Phase` and draws
a probe with two buttons, which is what made the keystore testable on a
phone. The list, the editor, the sync surface, the account screens and
the picture grid are `F111` through `F116`.

## Changes

### The crossing (Rust)

```yaml
core/bindings/flutter/src/api.rs:
  start(sink, database_path, read, write, remove), dispatch(id, command),
  secret_from_text, reveal_secret, and the binding's own error types.
  Its ten wrappers took a `Core` prefix, because a type's bare name has
  to be unique across everything the generator scans
core/bindings/flutter/src/actor.rs:
  the thread that owns the Session and a current-thread runtime with
  enable_all(); a mailbox; events onto the sink, then the reply. A
  second start() installs a new sink, drops the old one and swaps the
  store's closures
core/bindings/flutter/src/secrets.rs:
  SecureStore over three Dart closures, behind an Arc<Mutex<..>> so a
  second start() does not change the type parameter
core/bindings/flutter/src/third_party/:
  attribute stubs, one per enum the vocabulary declares. Without them a
  foreign enum with data crosses as an opaque handle and nothing fails
core/bindings/flutter/examples/second_device.rs:
  device B for the measurement — one process holds one session
core/bindings/flutter/tests/vocabulary_stubs.rs:
  both directions of the stub guard, proved able to fail
core/crates/keepclone-core/src/lib.rs:
  seven account-era names leave the crate root for a new `account_api`
  module, so no bare name is declared twice
core/crates/keepclone-core/src/account.rs:
  ServerConfig.token is a SecretString (F103's named follow-up)
core/crates/keepclone-core/fixtures/golden-path.json:
  ten steps over an open account, in the vocabulary's own serde JSON
core/crates/keepclone-core/tests/golden_path.rs:
  the replay through a real Session, plus the hole guard and the
  no-secret guard
```

### The seam (Dart)

```yaml
mobile/lib/core/core_bindings.dart:
  the one file naming package:keepclone_core; the generated free
  functions as an interface, so everything above is testable with no
  library present
mobile/lib/core/core_client.dart:
  CoreClient, Sent, CoreRefused, CoreAnsweredOtherwise, and the three
  helpers every typed extension is built on. `events` carries events and
  never an error, which is a promise and not an accident
mobile/lib/core/bridge_core_client.dart:
  it, over the real bridge. `start()` has a Stream where its Result
  would be, so a core that will not open reports that as an error on
  the event stream — and this is where that stops: the same verdict is
  what every command then throws, and a stream that can carry an error
  is one every screen has to remember an `onError` for
mobile/lib/core/core_account.dart  core_views.dart  core_notes.dart
mobile/lib/core/core_editor.dart   core_sync.dart:  the typed surface
mobile/lib/core/core_secrets.dart:        the two named crossings
mobile/lib/core/secure_store_adapter.dart:
  the keystore behind the core's one port; never throws, always times
  out, answers every failure as a value
mobile/lib/main.dart:
  the composition root, the phase route, and the probe
mobile/test/support/:
  the shared fake, the widget harness, and the golden path decoder
mobile/tool/measure/:
  the version check, and the whole slice against the real library and a
  running backend
```

### Documentation

```yaml
core/doc/architecture/bindings.md:
  nine new traps, two of which also carry what is true and untested by
  design: recovering from a dead actor takes two start() calls, and a
  send() racing the very first start() answers NotStarted. The five the crossing needed — the bare-name rule, the
  dashed crate name, the third-party override, where the generator
  writes a foreign crate's Dart, the fallible-callback panic — and four
  more: the actor thread owning the runtime, start() being idempotent,
  start() answering a Stream whose first event may be the error, and
  this file as a serial merge point. Plus the measured analyzer output
  for a field renamed in Rust
core/doc/slices/bindings-flutter/bindings-flutter.md:  the file map
mobile/doc/slices/core/core.md:
  a trap of its own: the secrets claim covers Command and Reply and
  reaches no further — StoreEntry and StoreWrite carry the keyring as a
  plain Dart String and print it, so nothing logs one
mobile/doc/architecture.md:
  the shape today, and how the shell reaches the core, with the
  sequence diagram for one command
mobile/doc/slices/core/core.md:
  the seam's rules, and how the fake reads the core's own fixture
mobile/CLAUDE.md:            the one shared-fake exception
doc/toolbox.md:
  the codegen row, the type-collision row, the tool/measure row
  rewritten for what it now does, a row for device B, and a row for the
  emulator proof
```

## Tests

```yaml
cd core && cargo fmt --check:                            clean
cd core && cargo clippy --all-targets -- -D warnings:    clean
cd core && cargo clippy --target wasm32-unknown-unknown \
             -p keepclone-wasm -- -D warnings:           clean
cd core && ANDROID_NDK_HOME=<ndk> \
  cargo ndk -t x86_64 clippy -p keepclone-flutter -- -D warnings: clean
cd core && cargo test:   70 suites, 777 passed, 0 failed, 34 ignored
cd core && cargo build -p keepclone-flutter:             clean
regenerating moves nothing:                              0 paths
the type-collision gate:                                 prints nothing
cd mobile/packages/keepclone_core && fvm flutter analyze: no issues
cd mobile/packages/keepclone_core && fvm flutter test:    19 passed
cd mobile && fvm flutter analyze:                         no issues
cd mobile && fvm dart format --output=none --set-exit-if-changed .: clean
cd mobile && fvm flutter test (no core library):          21 passed
cd mobile && KEEPCLONE_CORE_LIB=…/release/… \
  fvm flutter test tool/measure:                          3 passed
cairn arch check:  no mobile finding
```

By hand, on `emulator-5554` against the stack on `:8080`, from the
**packed release** library:

```yaml
Start and Phase answer:      "no account on this device" on first launch
ServerInfo answers:          "api 1, minimum 1" over http://10.0.2.2:8080
the keystore round trip:     enrol, then a COLD RELAUNCH settles at
                             "enrolled, not open" — both entries read
                             back — then Open, with a completed first
                             pass. The store holds two entries named
                             `keyring` and `device_token`, both ciphertext
a stale jniLibs stops it:    frb's content-hash message, in main() and
                             before runApp, from a library built at the
                             branch's base commit
a hot restart draws live:    the probe's transient text is gone and the
                             phase is re-read; zero unhandled exceptions
```

And on the host, against the same stack: enrol, a windowed list, a note
opened, two hundred keystrokes, a pass, and a second device's edit
reaching the open note as exactly one `NoteChanged { Remote }` with no
reopen.

```yaml
release library, 200 samples:
  the bridge alone (Command.phase):  median 133 us
  one keystroke:                     median 11291 us
```

## Documentation

Brought true, not appended to: `mobile/doc/architecture.md` described a
one-screen shell and now describes the seam; `bindings.md`'s trap about
the binding package needing no generator was reworded rather than
deleted, because the package still needs none to be **tested** — every
generated file is committed — and needs the codegen only to be
**regenerated**.

Left alone deliberately: `core/bindings/wasm/check/check.mjs` pins the
same schema version `crypto_vectors_test.dart` did and is presumably
stale the same way; the browser check is not in this task's gate.

## Follow-up

```yaml
a keystroke costs 11 ms in the core, and 0.13 ms of it is the bridge:
  measured on a release library over a real backend. It is one
  Operation::InsertText through the document and into the database. F113
  cannot await the core between keystrokes, and whether the write can be
  made cheaper is the core's question, inside boundaries this task could
  not cross
the binding's dead-actor path, and a restart above it: recovering from a
  dead actor takes two start() calls, ACTOR's mutex is held across
  resubscribe's wait, and neither is covered by a test. Raised at review
  and filed by the lead; bindings.md records what is true today
core/bindings/wasm/check/check.mjs: migratedTo is pinned to a schema
  version five migrations old
cairn: let a registry declare a foreign `package:` prefix and the one
  file allowed to name it, so F100's criterion is enforced by the check
  rather than by a grep
mobile: an i64 field crosses as PlatformInt64 — int on native, BigInt on
  web. Status.last_synced_at and the whole Schedule are i64
core: back-pressure on the event stream during a large pull is still
  unmeasured (U008's open item)
mobile: a view's lifetime across a hot restart — a second Start drops
  every view, so a shell reopens the ones its screens hold
upstream: flutter_rust_bridge's merge_duplicate_transformer keys types
  on the bare name across every scanned crate and logs the collision at
  INFO, which makes two same-named types a silent wrong answer
```
