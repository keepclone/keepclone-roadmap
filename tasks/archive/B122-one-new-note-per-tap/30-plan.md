# Plan — B122

## Open to veto

| Default | Why | Alternative |
| --- | --- | --- |
| The guard holds from the tap until the editor's route returns, released in `finally` | Also closes the push animation, when `+` can still be reached; while the editor is up `+` is covered, so the longer hold costs nothing | Release once the push starts: stops the second `CreateNote` only, leaves the animation window open |
| A tap inside the window is ignored silently, `+` stays drawn as it is | `_labelling` and `_storingLayout` treat a second tap this way; the window is milliseconds plus one animation | Grey `+` out (`onPressed: null`) while it holds: a visible flicker on every new note, and a `setState` for it |
| A plain `bool` field beside the other two guards, no `setState` | Nothing is drawn from it | A `ValueNotifier`: only earns its place if `+` is drawn from it |
| The tests extend the holding fake already in `notes_list_new_note_test.dart` (`_Holding`) | `T063` counts three copies of a holding fake already; a fourth is what it is cleaning up | A new fake in a new file |

## Analysis

```yaml
mobile/lib/notes/list/notes_list_screen.dart (e0c09c62):
  _writeANewNote (325-346): createNote, then _labelTheNewNote in a
    label's view, then `if (!mounted) return;`, then
    _pushAndDrainOnReturn(NoteEditorScreen(justCreated: true)).
    Nothing is checked or set; a second tap runs a second path.
  FloatingActionButton (815): onPressed: _writeANewNote
  existing guards: _labelling (131, 552-566), _storingLayout (89,
    675-689) - checked first, set before the await, cleared in finally
test/notes/list/notes_list_new_note_test.dart:
  _Keep (a FakeCoreClient answering CreateNote, AddLabel, the view);
  _Holding wraps it and holds AddLabel's answer until `label` completes
mobile/doc/architecture/notes-list.md:682-695: the paragraph on `+`
```

## Implementation Strategy

One `bool` on `_NotesListScreenState`, named for what it means (a new
note is being made and its editor is open), documented as the two
existing guards are. `_writeANewNote` returns at once while it is set,
sets it, and runs its current body inside `try`/`finally`, which
clears it. Nothing else in the function changes: the order create →
label → push and every sentence stay.

Rejected: disabling the button (veto row 2); a debounce timer (a
guessed duration, and a timer to dispose); guarding in the editor
(the editor cannot know a second one was pushed).

## Files to Modify

```yaml
mobile/lib/notes/list/notes_list_screen.dart: the flag, its doc
  comment, and the guard in _writeANewNote
mobile/test/notes/list/notes_list_new_note_test.dart: _Holding able to
  hold CreateNote too; the tests below
mobile/doc/architecture/notes-list.md: one sentence in the `+`
  paragraph - a second tap is ignored while a note is being made and
  its editor is open
```

## Task Checklist

1. Check the assumptions under Definition of done.
2. Add the flag and the guard.
3. Tests, each a claim to prove:
   - two taps on `+` while `CreateNote` is held, then released: one
     `CreateNote` sent, one editor pushed. Count pushes in a way an
     editor hidden under a second one would still be counted: an
     opaque route under another is offstage, and a default finder
     skips it.
   - the same in Work's view while `AddLabel` is held: one
     `CreateNote`, one `AddLabel`, one editor pushed.
   - after a refused `CreateNote`, a throwing one, and an editor left
     with back: the next tap makes a note and its editor opens.
   - each guard test fails with the guard removed (say so in the log).
4. The doc sentence.
5. The gate.

## Boundaries

- Do not change what `_writeANewNote` sends or in what order, or its
  sentences: `AddLabel` before the push is a trap on this file ("A new
  note's label goes on before its editor opens").
- Do not touch `_pushAndDrainOnReturn`, `_runCovered` or `_covered`:
  every route the list pushes goes through them.
- Do not touch `NoteEditorScreen` or the discard on close (`F006`,
  `B120`, `B121`).
- Do not grey out or hide `+`; when it is drawn (selection, trash)
  stays as it is.
- No new fake file, no change to `test/support/fake_core_client.dart`.
- Mobile only: no core, message or bindings change.
- Out of scope: `B128` ("Empty note discarded" waits behind another
  message), `B057`'s timing slips, `T063`'s merging of fakes.

## Definition of done

Product checks (`doc/toolbox.md`), from `mobile/`:

```bash
fvm dart format .
fvm flutter analyze
fvm flutter test
```

and `cairn arch check` from the root. No device step: the window is
too short to reach by hand reliably, and the widget tests drive the
real button.

Assumptions about the tree, to check before the first edit:

- `_writeANewNote` is the only caller of `createNote` under
  `mobile/lib`, and `+` its only trigger.
- `_Holding` in `notes_list_new_note_test.dart` is the only fake there
  that holds an answer.

## Risks

- A guard released only on the happy path locks `+` for good after
  one refusal; the release tests are what show it.
- A test that finds editors with a default finder passes with two
  editors pushed (one offstage under the other).
