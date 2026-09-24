# Log: B106

## Branch point

`fix/B106-ask-before-the-editor-trashes`, cut from `2b14a55` (main with
F143 merged), as checklist step 1 asks.

## Baseline, before the first edit

```text
fvm flutter analyze   No issues found! (ran in 12.0s)
fvm flutter test      02:05 +1386: All tests passed!
cairn arch check      10 findings (unused) — all notices under core/doc/slices/
```

## Red first

The seven tests of the group "the more sheet's Delete asks first" in
`mobile/test/notes/editor/note_editor_screen_test.dart`, run on the
unchanged screen (fake already answering `TrashWindow`):

```text
asks with the account's window   Found 0 widgets with text "Delete note?"
Delete trashes once and leaves   Found 0 widgets with type "TextButton" ... "Delete"
Cancel stays                     Found 0 widgets with type "TextButton" ... "Cancel"
a tap outside stays              Expected: an empty iterable
                                 Actual: (Command.trash(noteId: note-1))
window cannot be read            Found 0 widgets with text
                                 "The trash could not be read. Try again."
trashed elsewhere while asking   Found 0 widgets with type "TextButton" ... "Delete"
trashed note's sheet (guard)     passes before the change, as the plan expected
00:10 +1 -6: Some tests failed.
```

Each failed for the reason it names: no question, so the more sheet's
Delete trashed at once.

## Implementation notes

- `trashWindow()` is an extension in `lib/core/core_notes.dart`; the
  editor did not import it before. The import is inside the editor's
  own `core` edge (`mobile/lib/core/**`), so no slice change — but it
  is a hunk outside `_trash`, the list's import and the edge, which the
  plan's hunk list did not name. Likewise the editor's import of
  `widgets/confirm_trash.dart`.
- The list's import moved into the `../editor/` group to keep the
  import block sorted.

## Done gate

```text
fvm dart format .      Formatted 206 files (0 changed)
fvm flutter analyze    No issues found!
fvm flutter test       02:40 +1393: All tests passed! (baseline 1386 + 7)
cairn arch check       10 findings (unused) — the same core notices as the
                       baseline, nothing under mobile/
ls mobile/lib/notes/list/widgets/confirm_trash.dart
                       No such file or directory
grep -rn "confirmTrashNotes(" mobile/lib
                       editor/note_editor_screen.dart:697 (call)
                       list/notes_list_screen.dart:574 (call)
                       editor/widgets/confirm_trash.dart:20 (definition)
```
