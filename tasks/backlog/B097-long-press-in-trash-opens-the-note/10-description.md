# Stop a long press on a card in the trash opening the note

# Abstract

In the trash, a long press on a note opens it as a tap does, where Keep
selects the note instead. Whether a long press should do nothing, as the
old client had no selection in the trash, or select as Keep does, which
is new to this app, is open.

# Context

Found while executing `B071` (its `50-result.md`, Follow-up): "Under
the trash a long press ends as a tap and opens the note: no recognizer
claims it." In the notes list a long press selects; in the trash there
is no selection, so nothing handles the long press, and the card's
`InkWell` treats it as a tap.

```yaml
mobile/lib/notes/list/notes_list_screen.dart:264   the read-only editor
  opened from the trash
mobile/lib/notes/list/trash_view.dart              the trash's cards
mobile/lib/notes/list/widgets/note_card.dart:271-276   the long-press
  callbacks on the card's GestureDetector
```

Open: what a long press does instead.

- A: nothing (the minimal fix; the old client and `F120` had no
  selection in the trash).
- B: select, with Restore and Delete forever over the selection, as
  Keep does. That is new to the product and would be a v4 feature of
  its own.

# Goal

A long press on a trashed card does not open the note.

# Acceptance Criteria

- In the trash, a long press on a card does not open the editor (A), or
  selects it (B, if chosen).
- A tap still opens the read-only editor.
- A widget test covers the long press; it is seen red first.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `B071`'s `50-result.md`, Follow-up
- `note_card.dart:271-276`, `trash_view.dart`
