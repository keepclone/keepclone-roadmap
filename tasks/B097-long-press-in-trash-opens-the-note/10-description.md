# Stop a long press on a card in the trash opening the note

# Abstract

In the trash, a long press on a note opens it as a tap does, where Keep
selects the note instead. Until the trash has a selection of its own
(`B083`, v4), a long press there does nothing.

# Context

Found while executing `B071` (its `50-result.md`, Follow-up): "Under
the trash a long press ends as a tap and opens the note: no recognizer
claims it." Re-read in preparation at main `eeff67e3`:

```yaml
mobile/lib/notes/list/trash_view.dart:
  221-226  the trash's NoteCard: onTap only, no long-press callback
mobile/lib/notes/list/widgets/note_card.dart:
  306-310  the card's GestureDetector builds a long-press recognizer
           only when a callback is handed; with none, the InkWell's
           tap (330-331) wins on release, however long the press
mobile/doc/architecture/notes-list.md:374-375
  "In the trash a press neither selects nor lifts: its cards are drawn
  without a long press at all" - true of the callbacks, not of the
  effect
```

Decided in preparation, by default (open to veto, `30-plan.md`): a long
press does nothing. Selecting as Keep does, with Restore and Delete
forever over the selection, is `B083` (v4), which replaces this.
That Keep's trash selects on a long press is taken from `B071`'s
result and `B083`; it is not checked against Keep in this repository.

# Goal

A long press on a trashed card does not open the note.

# Acceptance Criteria

- In the trash, a long press on a card opens no editor and sends no
  command.
- A tap still opens the read-only editor.
- `notes-list.md` says what a long press in the trash does.
- A widget test covers the long press, red first; `fvm dart format .`,
  `fvm flutter analyze`, `fvm flutter test` and `cairn arch check` are
  clean.

# Evidence

- `B071`'s `50-result.md`, Follow-up
- The lines above at `eeff67e3`
