# F137 — result

## Commit

```text
feat(notes): open the list in the layout this device last chose

The grid/list toggle flipped a field the screen forgot, so every launch
opened on two columns. The toggle stores the layout through the core's
device setting, as the sort does, and the list reads it in the same
settings answer on open; a refused write leaves the layout and says
so. One layout lays out every destination, the trash included, as in
Keep.

Closes F137
```

Committed on `feat/F137-remember-the-list-layout`, one commit on top of
c79ead4.

## Summary

The list holds a `core.NoteLayout`, read from `settings().device` in
the same answer as the sort, and derives the column count from it in
one switch (`List` → 1, `Grid` → 2) for the notes, archive, label and
trash destinations alike. The toggle sends `SetNoteLayout` with the
other layout and flips only once the core has stored it; a refusal
says "The layout could not be changed. Try again." and changes
nothing; a tap while a write is out is ignored; a write that lands
after the screen went touches nothing. Where to look: `_toggleLayout`
and `_start` in `notes_list_screen.dart`.

## Changes

```yaml
lib:
  mobile/lib/core/core_sync.dart: setNoteLayout beside setNoteSort
  mobile/lib/notes/list/notes_list_screen.dart: _layout and
    _storingLayout replace _columnCount's field; _columnCount a getter
    over the layout; _start reads noteLayout; _toggleLayout; the class
    doc; the "not persisted" comment gone
test:
  mobile/test/notes/list/notes_list_screen_test.dart: _Account answers
    a stored layout and stores SetNoteLayout (or refuses it); six
    tests: opening, the inverted column-toggle test, a refusal, the
    toggle working again after one, a reopen, the trash, a retried
    settings read
  mobile/test/notes/list/notes_list_selection_test.dart: group
    'the layout': a second tap while a write is out, a write landing
    after the screen went
  mobile/test/auth/no_secret_is_rendered_test.dart: SetNoteLayout
    refused; the refused-list walk taps the toggle and sees its sentence
docs:
  mobile/doc/architecture/notes-list.md: the toggle's paragraph beside
    the sort's under "One screen, several destinations"
```

## Tests

```yaml
cd mobile && fvm dart format .:   176 files, 0 changed
cd mobile && fvm flutter analyze: No issues found!
cd mobile && fvm flutter test:    +1131, All tests passed!
grep "not persisted" notes_list_screen.dart:   nothing
grep -rn setNoteLayout mobile/lib | wc -l:     3 (plan corrected, log)
grep "_columnCount = _columnCount" mobile/lib: nothing
git diff --stat -- core frontend mobile/packages: empty
```

Every load-bearing test was seen red against its mutation; the table
is in `40-log.md`. Nothing was run on a device.

## Documentation

`notes-list.md` says what the toggle writes, when the list flips, what
a refusal and a late answer do, that the toggle's icon is the
default's until the settings answer, and that no view is re-opened. The
trash section's "no sort and no column toggle" stays true and was left
alone. `application-api.md` is F130's and was not touched.

## Follow-up

None.
