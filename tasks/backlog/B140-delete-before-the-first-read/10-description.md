# Say why the editor's Delete does nothing before the note has been read

# Abstract

In the editor, the More sheet's Delete can be tapped before the note's
first read has answered, and also after that read failed with trouble.
It asks "move to the trash?", and on a yes it does nothing and says
nothing. The person answered a question and saw no result.

# Context

## At 4c15ab2

```yaml
mobile/lib/notes/editor/widgets/editor_bottom_bar.dart:147-152:
  the More button is always enabled (onDisabledTap: null); the sheet's
  Delete tile (:243-249) calls onDelete
mobile/lib/notes/editor/note_editor_screen.dart:
  546-549 the strip is drawn under the note and under _CouldNotOpen
  769-793 _trash:
    unreadable -> say it cannot be read       (a refused first read)
    read the trash window, ask confirmTrashNotes
    `if (!going || !_editor.acceptsEdits) return;`  - a yes, silently
mobile/lib/notes/editor/open_note_editor.dart:
  229 unreadable is set only by a refusal
  235 acceptsEdits = isOpen && ... - false until the first read answers
  272-289 open: a failure that is not a refusal sets _trouble, not the
    lock, so unreadable stays false
```

When this happens:

- **The first read has not answered yet.** This window is short on a
  phone, and longer when the core is slow to start.
- **The first read failed with trouble** (`CoreUnavailable`, an
  unexpected reply). `_CouldNotOpen` shows Try again, and the strip
  under it still offers Delete.

The code at 26eabe0 does the same, so this was not introduced by
`B133`. `B133`'s preparation found it, and its review confirmed it.

In Keep a note opens at once, so there is no such window to compare
against. The nearest rule this app already has is that a greyed
control answers a tap with the reason (`_onDisabledTap`,
`note_editor_screen.dart:499-502`).

`T063` shares the dialog's wording across screens. This task is about
what happens after the answer, not about the question, so it is filed
on its own.

## Open question

- Either (a) Delete is withheld until the first read answers: `_trash`
  returns before it asks, with a sentence such as "The note is still
  opening." (or nothing while `_CouldNotOpen` is on screen). Or (b)
  Delete is asked, and after a yes the reason is said. (a) is the
  default: a question whose yes cannot be carried out should not be
  asked.

# Goal

A Delete tapped before the editor can trash the note never ends in
silence.

# Acceptance Criteria

- Before the first read answers, a tap on the More sheet's Delete does
  not end in a yes that does nothing: the question is not asked, or the
  yes is followed by a sentence. A widget test holds the first read back
  through a withholding fake core and fails at the base.
- The same after a first read that failed with trouble (`_CouldNotOpen`
  drawn). Tested.
- `cd mobile && fvm flutter analyze` is clean and `fvm flutter test` is
  green.

# Evidence

- Found in `B133`'s preparation and confirmed in its review
  (2026-09-25); already there at 26eabe0.
- `mobile/lib/notes/editor/note_editor_screen.dart:546-549, :769-793`
- `mobile/lib/notes/editor/widgets/editor_bottom_bar.dart:147-152,
  :243-249`
- `mobile/lib/notes/editor/open_note_editor.dart:229, :235, :272-289`
