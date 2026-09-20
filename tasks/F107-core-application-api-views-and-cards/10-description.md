# Give the core an application API: the vocabulary and the list side

# Abstract

The facade hands out every note in full and notifies nobody of a change,
so no shell can draw a list from it: there is no command vocabulary, no
event, and no projection a screen can window.

# Context

Unit 2a of `F100`, and the first half of what `ADR-0038` r4 calls "the
state a screen draws and the commands it accepts". **Rust only**, judged
by `cargo test`, and shared with `F099` in full: the web client consumes
this API unchanged or the cut has failed. It is the ground 2b (`F108`)
and 2c (`F109`) stand on — all three meet in the facade's surface and in
the one event enum, which is why this one goes first.

What is there now (`core/crates/keepclone-core/src/account/notes.rs`):
`notes()` answers `Vec<NoteListing>` — every note in the account, whole —
and nothing tells a caller that a pull moved one. `labels()` answers a
flat list. A trash window, a sort, a filter and a label view exist only
in Dart, in `frontend/lib/notes/presentation/notes_list/`.

## The rule the shape is held to

`U008` proposed the API and `U010` ran it through a Web Worker, where a
shape that will not cross `postMessage` does not compile. Twelve of its
types crossed **field for field**; every difference was `flutter_rust_
bridge`'s shape being dropped. So the rule is settled by use, not by
argument:

```yaml
nothing in the application API that a message cannot carry:
  - plain data in and out; ids, never a handle per note or per view
  - a view is opened, sized and answered for a range; its id is data
  - one event enum, carried by a StreamSink on frb and by messages in a
    worker
  - every command is asynchronous; the shell never blocks on the core
  - a refusal is a typed variant of the reply, never a string with a
    message
  - every count and offset is u32 or i64: usize crosses frb as BigInt
```

## What this unit builds

```yaml
the session:
  Start                a second Start drops every open view — the shell
                       that restarted knows none of their ids — and the
                       binding re-subscribes its sink rather than
                       refusing. U008: without it every Dart-only hot
                       restart ends in an unhandled exception, and it is
                       not obvious from the phone
views:
  OpenView(sort, filter) -> ViewId
  CloseView(view_id)       a screen that never closes one leaks a
                           projection per navigation (U008, confirmed by
                           use in U010)
  ViewCount(view_id) -> count, pinned_count
  ViewWindow(view_id, offset, count) -> [Card]
  filters:  Notes | Archive | Label(label_id) | Trash
  sorts:    the four the Dart list offers, each carrying its own
            direction so a direction that means nothing cannot be sent
the event:
  CoreEvent::ViewChanged  { view_id, from, to, origin }
  CoreEvent::NoteChanged  { note_id, origin }      (2b raises it)
  CoreEvent::StatusChanged{ }                      (2c raises it)
  Origin::Local { command_id } | Origin::Remote
  from/to are a half-open index range into the view's cards, computed by
  diffing the cards the view last answered against its new ones
the card:
  id, title, preview runs, pinned, colour, labels, shows_checkboxes and
  the attachment plan — everything note_card_metrics.dart reads, and
  nothing it does not
note commands:
  create, pin, archive, colour, add and remove a label, trash, restore,
  delete forever, move in the manual order
the trash window:
  the retention rule (ADR-0013, trashed_at) is the core's, so the trash
  view answers only what is still inside the window and the window
  itself is asked of the core; the Dart trash screen holds the constant
  today
```

**`origin` is the correction both spikes insist on.** Without it the
shell cannot tell its own keystroke coming back from another device's
edit, and ends up counting its commands in flight — which `U008`'s spike
did, and which is wrong the moment two screens are open on one note.

**The card is where the cut is load-bearing.** `frontend/lib/notes/
presentation/notes_list/layout/note_card_metrics.dart` (402 lines)
predicts a card's height before it is laid out, from the preview's runs
and the attachment grid's plan; `masonry_layout.dart` packs on those
predictions (`ADR-0031`, superseded as a decision but still the
behaviour `F112` ports). The `Card` this unit defines has to carry
enough for that prediction, or the shell starts parsing a body again.
`U008`'s and `U010`'s `preview: String` and `label_count: u32` are **not**
enough: the metrics measure a checklist row by row and a label chip by
its name's width.

## Settled at preparation, 2026-09-21

Each is vetoable when this task is accepted; none is left for the
executor.

```yaml
Range<usize>:     moot. No usize crosses and every offset is u32, so the
                  vocabulary uses half-open u32 pairs, as U010 already
                  wrote on its Operation enum. Nobody has to try a Range
                  through frb; F108 inherits the pairs
back-pressure:    coalesced in the core. A pass, and a local command,
                  raise at most one ViewChanged per open view — the
                  range a single diff of that view's cards reports. No
                  per-record events
a view's life:    a second Start drops every open view, and a command
                  naming an unknown or closed view is refused with
                  NoSuchView. No leak, no reaper
two devices:      a test-support fixture in the core, two accounts over
                  one fake server as tests/account_sync.rs already does,
                  placed where F108 and F109 reuse it. Not a command
per-device prefs: out of 2a. Sort and filter are parameters of OpenView;
                  where a preference is persisted is F109's
where it lives:   a module on keepclone-core beside account/. Both
                  bindings already depend on that crate alone, the
                  application slice already owns it, and a crate of its
                  own would add a slice and an edge for nothing
the trash's time: no card carries a countdown. Keep states the window
                  once, in a banner, and puts no per-note deadline on
                  any card (frontend/.../trash/widgets/trash_banner.dart);
                  what the core owns is the window itself and which
                  notes are still inside it
NoticeRaised:     F109's. Declaring it here needs the Notice type that
                  unit defines, and a variant no code path reaches is
                  what U010 left behind as a warning. Adding an event
                  variant to an internally tagged enum is additive
```

# Goal

A caller opens a view over the account, asks for a window of it, gets
`Card`s the shell can draw and size without reading a body, sends the
commands a list offers, and is told by one event which range of which
view moved and whether it moved because of its own command.

# Acceptance Criteria

- One `Command` vocabulary in and one `Reply` and one `CoreEvent` enum
  out, all plain serde data, internally tagged, with every refusal a
  typed `Reply::Refused { failure }`. No handle, no callback and no
  opaque type crosses.
- `OpenView` / `CloseView` / `ViewCount` / `ViewWindow` over the four
  filters and every sort, driven by `cargo test`; closing a view twice
  is refused with `NoSuchView`, and a closed view answers nothing.
- The order each sort produces is total and matches the Dart list's,
  tie-break for tie-break — including the note id that closes every
  order, which the Dart repository added because two notes written in
  one batch carry one second-resolution timestamp.
- A `ViewChanged` event names a half-open range, and a test pins that the
  range is the one that moved and not the whole view
  (`a_view_answers_only_the_range_that_moved` is `U010`'s name for it).
- A change that alters what a card draws without moving its position —
  another device's edit under the manual sort — is inside the range the
  event names.
- `origin` distinguishes a local command's echo from a remote landing,
  proved by a test with two devices over one server.
- The `Card` carries everything
  `frontend/lib/notes/presentation/notes_list/layout/note_card_metrics.dart`
  reads to predict a height — the preview's runs line by line, the label
  names, the colour, the pin, the checkbox flag, the ticked count, the
  truncation mark and each attachment's kind and dimensions — and the
  body never crosses for a card.
- Every note-level command a list offers exists and is tested: pin,
  archive, colour, label, trash, restore, delete forever, and a move in
  the manual order that writes a rank between two neighbours named by id
  (`ADR-0015`).
- The trash view answers only what is inside the retention window, the
  window is read from the account rather than compiled into a shell, and
  restoring a note clears its `trashed_at` rather than dating it
  (`ADR-0013`).
- A second `Start` drops every open view and refuses nothing.
- No count or offset crosses as `usize`.
- The vocabulary compiles for `wasm32-unknown-unknown`: it is not behind
  the `cfg` that keeps `Account` native, so `cargo clippy --target
  wasm32-unknown-unknown -p keepclone-wasm -- -D warnings` covers it.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean.
- `core/doc/architecture/` gains the page this API is described on, and
  `core/doc/slices/application/` names the module that arrived.

# Evidence

- `doc/design-notes/2026-09-20-working-over-the-bridge.md` — "The
  proposed application API", the commands, the event, the data, and what
  belongs to the gate
- `doc/design-notes/2026-09-20-the-same-slice-through-a-worker.md` —
  twelve types crossing unchanged; `close_view` and `origin` confirmed by
  use; the five groups the diff falls into
- `U008`'s and `U010`'s `50-result.md`
- `ADR-0038` r4, r5; `P001` r3; `ADR-0031` and `ADR-0022` as superseded;
  `ADR-0007`, `ADR-0013`, `ADR-0015`, `ADR-0033`
- `frontend/lib/notes/presentation/notes_list/` — the list this replaces,
  read as the specification of Keep's behaviour
