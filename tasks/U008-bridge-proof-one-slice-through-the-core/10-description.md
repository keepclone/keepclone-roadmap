# Drive one slice of the app through the bridge, and write down how working there feels

# Abstract

A throwaway slice on the Linux host: a windowed list, an open note,
typing, a second device's edit landing live, through
`flutter_rust_bridge` with typed models, streams, a hand-written Dart
interface, a fake, a cubit and one widget test; the write-up is the
deliverable.

# Context

One of the spikes ahead of F100's gate; F100 carries the map. The
Flutter binding exposes crypto and a storage handle and nothing else: no
`Account`, no stream, no model. The core has no change notification of
any kind and `Account::notes()` answers every note in full, in id order.
So the shape of the application API ADR-0038 r4 describes is undrawn,
and F100's first acceptance criterion ("no Dart file outside
`presentation/`") was written without seeing what a shell over it looks
like.

The cut this slice has to demonstrate, confirmed by the maintainer:

```yaml
rule_state:    core   which notes a view holds and in what order, what a
                      card shows, the editor's operations and undo, a
                      remote edit merging in, sync status, when to sync
view_state:    shell  in the platform's own state library: selection,
                      an open sheet, scroll, a drag in flight, the text
                      controller, combining core streams into one screen
platform_glue: shell  keychain, lifecycle, picker, theme, wiring, the
                      interface in front of the bindings and its fakes
```

`flutter_bloc` and stream-driven widgets stay; what a cubit may not hold
is a rule. The models are Rust structs the generator turns into typed
Dart classes, so a rename in Rust is a compile error in Dart after
regeneration and nothing is reached by string key.

The slice runs against a host `.so`, as the package's own test does,
with the spike's own Flutter Linux runner as the window, so it does not
wait for U007. Two `Account`s over one in-memory `FakeServer` stand in
for two devices, which is how
`core/crates/keepclone-core/tests/account_sync.rs` already drives the
facade — no backend, no network, no enrolment.

**One rule keeps the API from being shaped twice:** the browser reaches
the core by `postMessage`, so everything crossing is plain data — ids
and windows rather than a handle per object, one event enum. What a
message can carry the bridge can carry; U010 checks the converse.

## The questions this spike answers

Each is answered in the write-up with its evidence, or handed to F100's
gate with the options and what was measured:

- `StreamSink` events against polling after each call and pass; what an
  event names (a projection and a range, a note id, the status).
- Synchronous (`#[frb(sync)]`) against asynchronous calls for a
  keystroke, measured, and what the text field needs to stay coherent.
- An enum with fields wants `freezed` in the package, which
  `bindings.md` records as a trap avoided; struct-with-kind against
  taking `freezed` after all, judged on what the Dart reads like.
- `Account` awaits inside a tokio runtime (`sync.md`'s trap); who owns
  that runtime behind the bridge.
- Whether a `linux/` runner is worth keeping in the shell's tree as an
  unshipped development runner: rebuild-and-restart on the host against
  the same through `cargo-ndk`.

# Goal

The maintainer can read real code and a page and answer: what do I touch
for a layout change, for a new field, for a behaviour bug; where does a
context switch happen and what does it cost; is the cut the right one.

# Acceptance Criteria

- The slice runs: a list drawn from a windowed projection, a note
  opened, text typed, and an edit from a second account appearing in the
  open note without reopening it.
- It shows a hand-written Dart interface in front of the generated
  bindings, a hand-written fake of it, a cubit over its streams, and one
  widget test that reaches no core and no generated binding.
- The models crossing carry styled spans: a line's runs and their marks
  reach Dart as typed fields, not as a string or a map.
- A "how you work here" write-up walks the three changes named in the
  Goal file by file, with real excerpts from the slice, with measured
  rebuild and restart times on the host, and says what the IDE does and
  does not follow across the generated boundary.
- The per-keystroke round trip is measured both ways — the generator's
  default asynchronous call and `#[frb(sync)]` — and the write-up says
  which the text field can live with.
- The `freezed` question is decided on two readings of the same event
  enum, both written: an enum with fields, and a struct with a `kind`.
  The recommendation names which Dart the caller would rather read.
- The write-up proposes the application API as messages — plain data,
  ids rather than a handle per object, one event enum — as the thing
  unit 2 of F100 builds. A proposal, not the build.
- Each question above has an answer with its evidence, or is handed to
  F100's gate with the options.
- The write-up proposes the wording of F100's dependency-based
  acceptance test as confirmed or amended, and says whether ADR-0038 r4
  needs a clarifying revision.
- The code is a throwaway branch and stays there. What comes back to
  `main` is the write-up, and nothing else the result does not name as
  ready to keep.

# Evidence

- ADR-0038 r3, r4, r7; P001 r3
- `core/doc/architecture/bindings.md`, the generator's traps;
  `core/doc/architecture/sync.md`, the adapter's runtime
- `core/crates/keepclone-core/tests/account_sync.rs`, two accounts over
  one fake server through the facade
- `core/playground/`, the reference for driving the document from a shell
- `doc/design-notes/2026-09-20-shell-over-the-core-the-cut-and-the-order.md`
