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
any kind and `Account::notes()` answers every note in full. So the shape
of the application API ADR-0038 r4 describes is undrawn, and F100's
first acceptance criterion ("no Dart file outside `presentation/`") was
written without seeing what a shell over it looks like.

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

The slice runs against the host `.so`, as the package's own test does,
with `frontend/linux` or a bare runner as the window, so it does not wait
for U007. Two core accounts against one backend (or the sync crate's
fake server) stand in for two devices.

**One rule keeps the API from being shaped twice:** the browser reaches
the core by `postMessage`, so everything crossing is plain data — ids
and windows rather than a handle per object, one event enum. What a
message can carry the bridge can carry; U010 checks the converse.

## Open questions

- `StreamSink` events against polling after each call and pass; what an
  event names (a projection and a range, a note id, the status).
- Synchronous (`#[frb(sync)]`) against asynchronous calls for a
  keystroke, measured, and what the text field needs to stay coherent.
- An enum with fields wants `freezed` in the package, which
  `bindings.md` records as a trap avoided; struct-with-kind against
  taking `freezed` after all, judged on what the Dart reads like.
- `Account` awaits inside a tokio runtime (`sync.md`'s trap); who owns
  that runtime behind the bridge.
- Whether `linux/` is worth keeping as an unshipped development runner:
  rebuild-and-restart on the host against the same through `cargo-ndk`.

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
  widget test that reaches no core.
- A "how you work here" page in the result walks the three changes named
  in the Goal file by file, with measured rebuild and restart times on
  the host, and says what the IDE does and does not follow across the
  generated boundary.
- Each open question above has an answer with its evidence, or is handed
  to F100's gate with the options.
- The result proposes the wording of F100's dependency-based acceptance
  test as confirmed or amended, and says whether ADR-0038 r4 needs a
  clarifying revision.
- The code is a branch; nothing lands beyond what the result names as
  ready to keep.

# Evidence

- ADR-0038 r3, r4, r7; P001 r3
- `core/doc/architecture/bindings.md`, the generator's traps;
  `core/doc/architecture/sync.md`, the adapter's runtime
- `core/playground/`, the reference for driving the document from a shell
- `doc/design-notes/2026-09-20-shell-over-the-core-the-cut-and-the-order.md`
