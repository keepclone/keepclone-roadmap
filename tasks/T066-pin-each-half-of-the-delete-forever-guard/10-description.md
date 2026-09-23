# Pin each half of the trash's Delete-forever second-tap guard on its own

# Abstract

A second Delete forever while the first is out is stopped twice over:
the handler returns on `_busy`, and the buttons are drawn off. The one
test for it passes with either half removed, so neither is pinned.

# Context

- `mobile/lib/notes/list/trash_screen.dart:123-130`: `_once` returns
  early while `_busy`; `:143-151` `_deleteForever` runs through it.
- `:434-437`: every card's Restore and Delete forever get a null
  `onPressed` while `busy`.
- `mobile/test/notes/list/trash_screen_test.dart:474-495` ("a second
  tap on Delete forever while the first is out asks nothing and sends
  nothing more") taps the second card after `pumpAndSettle`, so the
  button is already drawn off and the handler guard is never reached;
  without the drawn-off half, the handler guard still stops it.
- The Restore test above it (`:438-472`) is the shape to match: two taps
  before a pump reach the handler, and `onPressed == null` is asserted.
- F120's `40-log.md` item 5 says "Each half was seen red alone"; for
  Delete forever this test does not carry that.

# Goal

Removing either half of the guard fails a test.

# Acceptance Criteria

- A test fails when `if (_busy) return;` is removed from `_once`: a
  second Delete forever reaches the handler before the screen redraws,
  and no second question is asked and no second `DeleteForever` sent.
- A test fails when `widget.busy ? null :` is removed from
  `onDeleteForever` in `_TrashMasonry`: the buttons are asserted drawn
  off while one is out.
- Each seen red against its mutation alone, recorded in the log.

# Evidence

Found reviewing F120 (`40-log.md` item 5). The second tap (`:488`)
lands after pumps (`:484`, `:486`) that have already redrawn the
buttons off, so it never reaches the handler.
