# Bridge the application API and hand the shell a core_client it can fake

# Abstract

The Flutter binding exposes crypto and a storage handle only; nothing of
the application API crosses it, and there is no Dart interface a screen
can be written against or a test can fake.

# Context

Unit 4 of `F100`, and the contract everything under it rests on. It
bridges what `F107`, `F108` and `F109` built, regenerates both halves,
and hands the shell a **hand-written Dart interface** with hand-written
fakes and a widget-test harness over them. No screen is in scope.

**This is a serial point, and it stays one for the project's life.**
`core/bindings/flutter/src/api.rs` plus the committed generated halves
are about 5 500 lines across two languages; `U008` measured a `generate`
at 15-21 s and found that two people adding a field to the application
API in the same week merge generated code. So: this unit lands alone, and
**every later unit that needs a new message goes through a small change
here** rather than editing `api.rs` on its own branch.

## Why it waits for all three core units

A bridge over `F107` alone would let the list start earlier, and it was
considered. It is refused because it moves the merge point rather than
removing it: `F113` (the editor) and `F115` (the sync surface) would then
each have to add their own messages to `api.rs`, in parallel, which is
exactly the conflict this unit exists to prevent. One crossing, then five
shell units against fakes, is the cheaper shape. The chain is three deep,
not four, because `F108` and `F109` both follow `F107` and can run beside
each other.

## What this unit builds

```yaml
core/bindings/flutter/src/api.rs:
  free functions over ids and plain data; one StreamSink<CoreEvent>
  an actor thread owning the account, with a current-thread tokio runtime
    built with enable_all() — sync.md's trap: awaiting sync_pass outside
    a runtime panics with "there is no reactor running"
  the asynchronous default. Not #[frb(sync)]: 12 µs against 130 µs, both
    far inside a frame, and a blocking call is a channel round trip to
    another thread whose worst case is a frozen frame (U008)
  start() answers a second call by replacing the event sink — without it
    every Dart-only hot restart ends in an unhandled exception
  nothing opaque crosses; the Sync bound would refuse it anyway
the generated halves:
  regenerated and committed, on all three sides; flutter_rust_bridge
  pinned without a caret
  freezed in the shell package only — the command set and the event
  stream are sum types, which is what freezed is for. The trap on
  core/doc/architecture/bindings.md stands for keepclone_core, whose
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

## Two things F103 left for this unit

- **`SecretString` arrives in Dart as a plain `String`**, and
  `flutter_rust_bridge` generates a `toString()` that prints every field.
  Whatever bridges `RecoveryKit`, `CreatedAccount` and `MintedApiKey`
  owns keeping a secret out of a log line
  (`core/doc/architecture/account.md`).
- `ServerConfig.token` is a `String` with a hand-written `Debug`; it
  redacts but is not zeroized. Making it a `SecretString` is a line of
  work for whichever task next opens that signature, and this is it.

## Open questions

- Whether the interface is one Dart class or one per subject (notes,
  editor, sync, account). A single interface is one fake; several are
  smaller fakes and more wiring.
- Whether `mobile/` keeps one slice that owns the binding, or the
  interface sits in a `core/` slice with each feature slice depending on
  it through a port. The registry rule below has to be expressible
  either way.
- How the generated files are kept honest in review: a diff of 5 500
  generated lines is not read, so something has to say the two halves
  were regenerated from the same `api.rs`. `U008` found frb's content
  hash does it at runtime; nothing does it at review.

# Goal

A screen in `mobile/` is written against a Dart interface, tested against
a hand-written fake with no core library present, and runs on a device
against the real core without a line of it changing.

# Acceptance Criteria

- Every command and event `F107`, `F108` and `F109` built crosses the
  bridge, and the slice `U008` drove end to end runs on a device from
  `mobile/`: a list from a windowed view, a note opened, text typed, and
  a second device's edit landing in the open note with no reopen.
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
- No secret is printed by a generated `toString()`; a test pins it.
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
- `core/doc/architecture/bindings.md` and `sync.md`'s runtime trap
- `frontend/test/support/` — the harness this replaces
