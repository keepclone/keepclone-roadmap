# Keep what was typed when a keystroke is refused for an out-of-date view

# Abstract

When the core refuses a keystroke with `ViewOutOfDate`, the editor asks
for a read and repaints the field from it. Every keystroke sent after
the refused one names the same stale view and is refused too, and the
repaint draws the note without any of them: everything typed between
the first refusal and the completed read disappears from the field. The
shell holds no unsent text across the repaint, so nothing can bring it
back.

# Context

## The path, at e185e52

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  566-583   _sendEdit: every operation names `_view`, the view of the
            last read, and is sent without waiting; a refusal counts
            the act refused (_actRefused) and goes to _afterFailure
  985-1000  _afterRefusal: ViewOutOfDate wants a reconcile, "reading
            the note again is the whole answer"
  699-759   the reconcile waits for nothing in flight and re-asks while
            the generation moves, so under continuous typing it runs in
            the first gap between keystrokes - and every keystroke
            before that gap is refused against the same view
  784-809   _show: draws the note read; the field's text becomes the
            note's, and what was typed and refused is not in it
```

`T045` recorded the cost next to the view log's bound: past it,
everything typed between the refusal and the next read is repainted
away.

## When it is reached

- **A fork reset under an open editor** (`B151`): today only when the
  shell's drawn view is above 0; once `B151` lands, on every reset with
  typing in flight, because `B151` turns today's misplaced keystrokes
  into refused ones. Those keystrokes were typed after the reset pass
  and are not in the copy either.
- **The view log's bound** (`KEPT`, 64 unseen changes): `T045` counted
  it unreachable in practice (at least 22 passes moving the note with no
  read completing between them).
- Any future refusal of a view, whatever makes it.

Keep never takes back characters a person has typed; it has no view to
refuse.

## Placement

v2.1: the loss is visible (the field repaints without the characters),
bounded to what was typed in one burst without a gap, and reachable
today only through a fork reset under a live editor, which ADR-0027
makes rare. Whether it has to travel with `B151` into v2.0 is `B151`'s
open question.

## Fix shapes (not decided)

```yaml
hold_and_replay (mobile):
  the editor keeps what it sent and was refused (or the field's text
  against the last read), and after the read replays it against the new
  view: as operations at mapped offsets, or as a diff of the field
  against the note read. Cost: a second model of the field in the
  shell; the replay's offsets are counted against text the person may
  not have seen yet (after a reset, a different note), so where the
  replayed text lands is itself a product question
answer_the_rebased_position (core):
  instead of refusing, the core places the operation and answers where
  it put it, so nothing is refused while the view log holds the change.
  Cost: needs a mapping from the old view to the new document; across a
  fork reset there is none (the document it was counted in is gone), so
  this covers the bound's case and not the reset's without a further
  rule for where text typed against a replaced document goes
```

## Open questions

- Which shape, or whether the two cover different cases (the bound by
  the core, a reset by the shell)?
- After a fork reset, where should text typed against the replaced
  version go: into the note at the caret the read gives, or onto the
  copy, which holds the rest of what this device wrote?

# Goal

A keystroke refused for an out-of-date view does not take what the
person typed out of the field; it ends up in the note, or somewhere the
person is told of.

# Acceptance Criteria

- A widget test with the fake core refusing a burst of keystrokes with
  `ViewOutOfDate` until a read: after the read the characters typed in
  the burst are in the note and in the field. Red at e185e52.
- The fork-reset case, with the core's answer as `B151` leaves it:
  where the refused text ends up follows the answer to the second open
  question, and a test pins it.
- The mobile gate in `mobile/CLAUDE.md` is clean (and the core's, if the
  core half is chosen).

# Evidence

- `mobile/lib/notes/editor/open_note_editor.dart:566-583, 699-809,
  985-1000` (at e185e52)
- `T045`'s description: "the repaint drops all of them — everything
  typed until the reconcile lands"
- `B151`: the reset path that reaches it
- Found in `T045`'s and `B050`'s preparation, 2026-09-26
