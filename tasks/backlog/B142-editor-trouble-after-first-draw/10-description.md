# Say it when the editor meets trouble after the note is drawn

# Abstract

Once a note is on screen, the editor handles a refusal from the core
through the lock, the trash lock or the gone close. It does not handle
the other kind of failure: the core not answering at all, or answering
with a reply the command cannot have. That failure is stored in a field
that nothing draws. The person keeps typing, and nothing tells them the
core may not be taking what they type.

# Context

## At 4c15ab2

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  254-258 trouble: "trouble after the note is drawn is kept here and
    drawn nowhere yet"
  272-289 open: before the first draw, trouble -> _CouldNotOpen
  728-733 the reconcile: `on Object catch (went) { _trouble = went;
    _notify(); }`
  956-963 _afterFailure: a write's failure that is not a CoreRefused
    -> _trouble, _notify
  235 acceptsEdits does not read _trouble: edits go on
mobile/lib/notes/editor/note_editor_screen.dart:
  493-494 _couldNotOpen = !isOpen && (trouble != null || unreadable):
    the only reader of trouble, and it is false once the note is drawn
```

B133's preparation found this at 26eabe0 (`open_note_editor.dart`
around :234-238 and :676-678 there). It does not loop: `_trouble` asks
for nothing again, and the next keystroke or reconcile goes through as
usual. What happens is silence. If the core has gone (the case
`B047` covers), every keystroke after that fails the same way, and the
person is not told.

`T063` shares one trouble widget across the list and `F120`'s screens.
It does not name the editor, and the editor needs a decision about
what trouble does to the note after it is drawn, not a copy of that
widget. This task is about that decision. If `T063` lands first, its
widget or sentence is the one to reuse.

## Open questions

- **What the editor does after the draw.** The options:
  - (a) Say it once in a snackbar ("The app could not reach its own
    core. Try again.", the sentence the editor already uses at
    `note_editor_screen.dart:410`) and keep taking edits.
  - (b) Treat it like the lock: stop taking edits and say it, with a
    Try again that reads the note.
  - (c) A banner that stays until a read answers.
  (a) is the smallest; (b) is honest if the core is gone for good. The
  choice depends on how often `CoreUnavailable` is transient on a
  phone, which is `B047`'s ground.
- Whether a later successful read clears it, as it does for the lock.

# Goal

After the note is drawn, trouble from the core is said to the person,
and the editor's behaviour afterwards is a decision written down, not
an accident.

# Acceptance Criteria

- A reconcile after the first draw that fails with `CoreUnavailable`
  leads to a sentence on screen. A widget test drives it through the
  fake core and fails at the base.
- The same for a write that fails that way (`_afterFailure`). Tested.
- What the editor does next (keeps edits or locks) matches the chosen
  option, is pinned by a test, and is written in the getter's doc in
  place of "drawn nowhere yet".
- `cd mobile && fvm flutter analyze` is clean and `fvm flutter test` is
  green.

# Evidence

- Found in `B133`'s preparation (2026-09-25), at 26eabe0.
- `mobile/lib/notes/editor/open_note_editor.dart:235, :254-258,
  :272-289, :728-733, :956-963`
- `mobile/lib/notes/editor/note_editor_screen.dart:493-494`
- `T063` (one trouble widget), `B047` (the core's thread dies).
