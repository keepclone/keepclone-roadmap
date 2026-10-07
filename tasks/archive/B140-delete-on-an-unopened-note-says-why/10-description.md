# Say why Delete does nothing on a note that has not opened

# Abstract

In the editor, Delete in the More menu can be tapped before the note has
finished opening, or after it failed to open. It asks whether to move
the note to the trash, and on yes it does nothing and says nothing. The
person answered a question and saw no result.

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

## At 688e613c (preparation, 2026-10-07): no longer reachable

Re-read after `B142`, `B152` and `B156`. Neither case in the list above
still reaches a silent yes:

```yaml
a first read that failed:
  open_note_editor.dart:375-392 open: a refusal locks (_readRefusal),
    any other failure sets _trouble; unreadable (:312-313) is true for
    both since B142
  note_editor_screen.dart:849-853 _trash: `if (_editor.unreadable)`
    says the lock's sentence ("The app could not reach its own core, so
    this note cannot be edited." for trouble) and asks nothing
  mobile/doc/architecture/editor.md, the lock's section: "Only the
    more sheet's Delete and Labels say the lock's sentence then"
  not pinned by a test: B141 adds one (it works in the same state)
the first read not answered yet:
  editor_bottom_bar.dart:218-224 the More sheet opens only after
    readStamps -> readAgain (a Note read) has answered
  core_client.dart:25-29 commands are answered in the order they were
    sent; open() sends its Note read the moment OpenNote answers,
    which is before any tap is handled
  note_editor_screen.dart:857-863 _trash sends TrashWindow, so it is
    answered after the first read; the question is asked only once
    the first read has answered, and then unreadable or isOpen holds
  what is left: Delete tapped in the few milliseconds between the
    sheet's read answering and a first read that then fails. Not a
    window a person can hit
```

A test that holds the first read back while answering a later command
shows a core that answers out of order, which the real one does not.

**Recommendation: deprecate.** The lead or the maintainer decides; the
status is left as it was.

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

Deprecated 2026-10-07 by the v2.1 lead: B142 already makes Delete say the lock sentence after a failed first read, and before that read answers the silent path is unreachable because the client answers in order; the one missing test moved to B141.
