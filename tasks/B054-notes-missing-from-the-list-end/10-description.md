# Prove the notes list ends whole when notes go while it is read

# Abstract

The notes list reads the core in two steps: how many notes there are,
then the notes. When notes are deleted between the two, the second step
answers fewer than the first said, and the list is drawn shorter than
the count. A review read this as notes missing for good. They are not:
the list is never shorter than what the core holds, and the change
that shortened it is always drawn next. Nothing tests that, and the
comment there does not say why, so the next reader may "fix" it with a
second read on every such change.

# Context

```yaml
mobile/lib/notes/list/open_notes_view.dart _spliced
  the break: a position neither the window nor the held list can fill
  ends the list
mobile/lib/notes/list/open_notes_view.dart _toFetch
  a later draw widens its window to every position the held list lacks
mobile/lib/notes/list/open_notes_view.dart _followed, _drain
  a ViewChanged is unioned into the pending range and drawn
core/crates/keepclone-core/src/application/views.rs View::window
  a window past the end answers the cards there are
core/doc/architecture/application-api.md
  "The projection, and how a range is computed": one ViewChanged per
  open view per command or pass that moved it, over both lengths
```

Why the short list is not a hole, from the code on main plus `B052`:

1. Every reprojection that moves a view raises a `ViewChanged` over
   the old and the new length, and a view whose update fails raises
   one over every card it held. So a window shorter than its count
   always has an event on its way.
2. A window shorter than asked stops at the view's new end. The break
   in `_spliced` comes at or after that end, so the list is never
   shorter than the view the window read.
3. The event goes through the drain like every change (`B052`). Its
   draw re-reads the count, and the event's range, over both lengths,
   names every position past the short end, so the tail is read in
   that draw. `_toFetch`'s widening to every position the held list
   lacks is not what reads it here; the widening is what reads a
   failed view that grew, whose next count walks every note and raises
   no event past the old length.

A second read on every short window would send what the event's draw
already sends: the cost `B052` removed from the first draw.

Decided (lead, 2026-10-10): the task is reshaped into tests and a
comment, and its first shape, a bounded second read on every short
window, is dropped. A short window stops at the view's new end, and the
core's `ViewChanged` over both lengths reaches the drain, so the list
already has a way to fill itself. This task pins that path with tests
so it stays true. Cancelling the task instead was left to the
maintainer, who placed it in v2.1.

# Goal

A test holds the claim that a list read across a change ends whole, and
the code and the notes-list doc say why a short window needs no second
read.

# Acceptance Criteria

- A list whose notes go between its count and its window ends with the
  cards the core holds afterwards, every one as the core now reads it,
  and asks the core for nothing beyond the event's own draw.
- The same holds when the list already held cards before the draw,
  and on the draw that follows a re-opened view (`B053`).
- `_spliced`'s comment and `mobile/doc/architecture/notes-list.md` say
  why a short window is not a hole, where the next reader of
  `open_notes_view.dart` is pointed to it.
- No behaviour of `OpenNotesView` changes.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F112`'s review: `_spliced` breaks on a short window and drops the
  tail silently
- `mobile/lib/notes/list/open_notes_view.dart` `_spliced`, `_toFetch`,
  `_followed`, `_drain`
- `core/doc/architecture/application-api.md`, "The projection, and how
  a range is computed", and `View::window` in
  `core/crates/keepclone-core/src/application/views.rs`
- `B052` (`50-result.md`): every draw goes through one drain
