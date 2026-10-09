# Result: T057

Branch `refactor/T057-side-menu-borrows-from-the-editor`, tip
`ea74b9fa`, cut from b2bd3f89.

## Commit

Committed on the branch, with the lead's permission:

```text
refactor(mobile): let the side menu and the trash take their words from shared

The list imported the editor's say_why_disabled.dart for the not-built
dialog and the sentence a delete forever refused over an unread change
says. Its slice file allowed that import while saying the editor is
reached through its screen alone, so the check passed with the rule
broken. Both are said by the list and the editor, so they move to
shared, and the editor entry names its three ports: the screen and the
two questions.

Closes T057
```

Steps the lead's brief took over: the status changes (`roady task
start` and `roady task review` were not run here), the store commit,
and the repository commit, made here on the lead's permission.

## Summary

`sayItIsNotBuiltYet` moved, unchanged, to the new
`mobile/lib/shared/not_built_yet.dart`; `notDeletedOverAnUnreadChange`
moved, same name and words, to `mobile/lib/shared/shared_words.dart`.
The list now imports nothing from the editor but the screen and the two
questions T063 placed there (plan row 1). The list's slice file drops
the `say_why_disabled.dart` port and its reason names exactly those
three. Look first at `mobile/doc/slices/list/meta.yml` and the two
moved pieces.

## Acceptance Criteria

- **Both pieces live under `mobile/lib/shared/`, reached there by the
  list and the editor.** `git grep` at `ea74b9fa` over `mobile/lib`:
  `sayItIsNotBuiltYet` is defined in `shared/not_built_yet.dart:4`,
  imported by `notes_drawer.dart:6` and `editor_bottom_bar.dart:3`;
  `notDeletedOverAnUnreadChange` is defined in `shared_words.dart:26`
  and read by `trash_actions.dart:112` and `say_why_disabled.dart:113`
  (which already imported `shared_words.dart`). On b2bd3f89 the same
  grep finds both defined in `say_why_disabled.dart` and imported from
  it by the drawer and `trash_actions.dart`.
- **`list/meta.yml` names no `say_why_disabled.dart`; the editor
  reason names every port.** `git grep say_why_disabled` over
  `mobile/doc/slices/list` finds nothing at `ea74b9fa` and
  `meta.yml:55` on b2bd3f89. The `why` now opens "Three ports: the
  screen and two questions" and names the trash question and the
  delete-forever question; the three `via` lines are exactly those
  files.
- **The old import is a finding; the tree has none.** Probe, reverted
  before the commit: with `import
  '../../editor/widgets/say_why_disabled.dart';` added to
  `notes_drawer.dart`, `cairn arch check` printed
  `mobile/lib/notes/list/widgets/notes_drawer.dart:7: imports
  mobile/lib/notes/editor/widgets/say_why_disabled.dart, which no via
  of may_depend_on 'editor' covers; …` / `1 finding (imports).` and
  exited 2. Without the probe it prints `no findings`. On b2bd3f89 the
  same import passes, since the `via` allowed it.
- **The dialog and the sentence are unchanged, word for word.** New
  test `Help & feedback closes the drawer and says it is not built
  yet, over the list` (none existed); the editor's `a control that
  belongs to a later unit says so` passes unchanged. The sentence's
  pins in `trash_view_test.dart` (`a note changed elsewhere in a way
  this device cannot read …`) and `note_editor_screen_test.dart`
  (:1722) spell the words literally and pass unchanged.
- **Analyze and test clean.** `fvm flutter analyze`: `No issues
  found!`. `fvm flutter test`: `+2081: All tests passed!`.

The new tests can fail: with the dialog's title set to a fixed `'x'`,
both the shared test of the title and the drawer test failed (`-2`);
with OK made to do nothing, `OK closes the dialog` failed. Both
mutations were reverted before the final runs.

## Changes

- `mobile/lib/shared/not_built_yet.dart` (new): `sayItIsNotBuiltYet`,
  the dialog a control of a later unit answers with.
- `mobile/lib/shared/shared_words.dart`: gains
  `notDeletedOverAnUnreadChange`; its comment's last sentence now says
  the trash and the editor both say it.
- `mobile/lib/notes/editor/widgets/say_why_disabled.dart`: loses the
  two pieces; everything else is untouched.
- `mobile/lib/notes/list/widgets/notes_drawer.dart`,
  `mobile/lib/notes/list/trash_actions.dart`,
  `mobile/lib/notes/editor/widgets/editor_bottom_bar.dart`: imports
  repointed.
- `mobile/doc/slices/list/meta.yml`: the `say_why_disabled.dart` port
  is gone; the editor reason names the three ports; the `shared` reason
  names the sentence and the dialog.
- `mobile/doc/slices/list/list.md`, `mobile/doc/slices/shared/shared.md`,
  `mobile/doc/slices/editor/editor.md`: the edges and the file list say
  the same.
- `mobile/test/shared/not_built_yet_test.dart` (new) and
  `mobile/test/notes/list/notes_drawer_test.dart`: the tests below.

## Tests

- Added: `the dialog is titled with what was tapped and says it is not
  built yet`, `OK closes the dialog` (not_built_yet_test.dart); `Help &
  feedback closes the drawer and says it is not built yet, over the
  list` (notes_drawer_test.dart).
- `fvm dart format .`: 0 files changed. `fvm flutter analyze`: clean.
  `fvm flutter test`: 2081 passed, none failed. `cairn arch check`:
  `no findings`. Nothing was run on a device.

## Documentation

Updated: the three slice pages and the list's `meta.yml`, above.
Left alone: `mobile/doc/architecture/notes-list.md` (it says a
not-built tile "answers a tap by saying so", still true) and
`mobile/doc/slices/app/meta.yml` (plan boundary).

## Follow-up

None filed. Test imports across slices stay T110's (plan row 8).

## Noticed

- B200, B201 and B208 cite line ranges in `say_why_disabled.dart`;
  every line from the old 108 on moved up by ten, and the end of the
  file lost the dialog. Those tasks were not edited.
- `mobile/doc/slices/shared/shared.md:22` says "the drawer's tiles", plural; the drawer has one not-built tile (reviewer's nit, not changed after the review).
