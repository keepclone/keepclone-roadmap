# Result: D031

Branch `doc/D031-trashed-note-text-stays-selectable`, tip `73030dee`,
one commit on 9436ff80.

## Commit

Committed under the lead's permission (73030dee):

```
doc(editor): say a locked note's text stays selectable, and pin it

A trashed or locked note could be selected and copied, but only by
Flutter's default: no test held it and the editor's page did not say
it was meant, so a field that tied selection to readOnly would take it
away with nothing failing. A widget test now long-presses and copies a
word in a trashed note's body, title and checklist row, and checks
nothing can be typed. editor.md says why under the trash lock, with a
trap on the three fields and the screen, and the differences page
links there in plain words.

Closes D031
```

Steps the lead's brief took over: the status commands (`roady task
start`, `roady task review`) and the store's commit; the branch cut
from 9436ff80, not `main`'s tip.

## Summary

Nothing under `mobile/lib/` changed. A new widget test pins the
behaviour; `editor.md` gains a `###` heading with a trap inside the
trash section; the differences page links that heading and loses its
transition wording and the word "frozen".

## Acceptance Criteria

```yaml
editor.md says it, and the link lands there:
  evidence: >
    mobile/doc/architecture/editor.md, "### A locked note's fields turn
    read-only, not unselectable", inside "A note in the trash is locked
    by the read that says so": the fields are read-only but stay
    selectable, for every lock, and why (a kept copy's text, or text
    the core never stored, is worth copying out; Keep has neither).
    doc/differences-from-keep.md links
    editor.md#a-locked-notes-fields-turn-read-only-not-unselectable;
    `cairn context` on the four bound files prints that same anchor.
    On 9436ff80 the link had no anchor and the trash section said
    nothing on selection.
  shows: met

a person's gesture selects and copies, nothing can be typed, a test fails without it:
  evidence: >
    mobile/test/notes/editor/note_editor_trash_selection_test.dart,
    group "a trashed note's text can be selected and copied, and
    nothing can be typed": "in the body", "in the title", "in a
    checklist row". Each long-presses a character inside a word. While
    the toolbar is open it checks the toolbar offers no Cut and no
    Paste; the clipboard stub says it holds text, so a writable field
    would offer Paste. It then taps Copy, checks the clipboard got that
    word, and checks no keyboard is attached to any field. Green at
    the tip.
    Red under `enableInteractiveSelection: !readOnly`: all three fail
    with all three fields mutated; with one field mutated at a time
    only that field's test fails ('Found 0 widgets with text "Copy"').
    The typing half, each check alone, with the body field
    `readOnly: false`: the keyboard check fails "in the body" at
    hasAnyClients (Expected: false, Actual: <true>); with the keyboard
    check removed, the Cut check fails ('Found 1 widget with text
    "Cut"'); with the Cut check removed too, the Paste check fails
    ('Found 1 widget with text "Paste"'). Every mutation reverted.
  shows: met

the mobile gate is clean:
  evidence: >
    from mobile/: `fvm dart format .` 248 files, 0 changed;
    `fvm flutter analyze` "No issues found!"; `fvm flutter test`
    +2138 "All tests passed!". From the root: `cairn arch check` "no
    findings".
  shows: met
```

## Changes

- `mobile/test/notes/editor/note_editor_trash_selection_test.dart`
  (new): the three gesture tests, with a small fake core holding one
  trashed note and a clipboard stub that records what is copied and
  says it holds text.
- `mobile/doc/architecture/editor.md`: the `###` heading under the
  trash section, its `trap:` block binding `note_body_field.dart`,
  `note_title_field.dart`, `widgets/checklist_row.dart` and
  `note_editor_screen.dart`, what keeps selection on (the fields'
  default, the screen's `Listener`), what keeps typing out
  (`readOnly`), and why.
- `doc/differences-from-keep.md`: heading and text say "locked" in
  plain words instead of "frozen", "This app" instead of "The current
  client", "kept copy" instead of "conflict copy", and the link carries
  the anchor.

## Tests

Gate as above. The new file alone: 3 passed. Nothing run on a device.

## Documentation

Updated: `editor.md` (the new heading), `differences-from-keep.md`.
Left alone: the read and write lock sections of `editor.md` (B202's)
and the kept-copy section (F124's); the new heading points to the lock
sections as "below" rather than repeating them.

## Follow-up

None.

## Noticed

- ADR-0024 (line 320) still calls a quarantined note "a frozen note";
  it is a record outside this task's lines.
- The comment on `_Trashed` in the test (around :147) still says "and the commands it took", though no check reads those commands now (reviewer's nit, not changed after the review).

Rebased by the lead onto a84dd2ea with no conflict; the accepted tip is `fee5867e` (the same change as `73030dee`); format, analyze, 2139 tests and the architecture check were rerun clean on it.
