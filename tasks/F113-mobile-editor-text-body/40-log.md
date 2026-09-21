# Log

## Baseline, at `be400e5`

Every line of the executor's gate was run before the first edit, and
every one answered what the plan said it would.

```text
cd mobile && fvm flutter analyze                     No issues found!
cd mobile && fvm flutter test                        +21: All tests passed!
cd mobile && fvm dart format --output=none --set-exit-if-changed .   clean
cairn arch check 2>&1 | grep "mobile/" | wc -l       0
grep -rn "^import 'package:keepclone_core" mobile/lib | wc -l            1
grep -rn "^import 'package:keepclone_core" mobile/test mobile/tool | wc -l  0
grep -rln "revealSecret\|secretFromText" mobile/lib | wc -l              1
grep -n "appflowy\|flutter_bloc\|drift" mobile/pubspec.yaml | wc -l      0
grep -rn "\.text = " mobile/lib/notes | wc -l                            0
grep -rn "package:keepclone/notes" mobile/lib/core mobile/test/core | wc -l  0
```

Branch cut from `be400e5878568489e0c56e714d4a49817ab499a9` as
`feat/F113-mobile-editor-text-body`.

## `package:test` is not a dependency of this tree

`mobile/CLAUDE.md` says unit tests use `package:test` and widget tests
`package:flutter_test`, but `mobile/pubspec.yaml` carries only
`flutter_test`, and `pubspec.yaml` is one of the files this unit may not
touch. The input layer's tests were written against `package:test`
first and would not resolve.

They import `package:flutter_test/flutter_test.dart` instead, which
re-exports the same `test`/`group`, and which is what every test already
in this tree imports. No dependency was added.

## A repaint was being read as a keystroke, and it ate a test's refusal

Found by two failing tests rather than by reading the code, and worth
writing down because the shape recurs wherever a `ChangeNotifier` and a
`TextEditingController` are the same object.

`NoteBodyController.showRuns` repaints the marks by calling
`notifyListeners()`. The listener that maps a reported value to
operations was guarded only while a *value* was being written, so a
repaint reached it as though the platform had reported something. On a
freshly built controller the selection is `-1`, and the first repaint
therefore looked like the caret moving from nowhere to somewhere: the
editor sent a `CaretMoved` nobody made, which ends the typing undo step
— and, in the test that refuses the next edit, consumed the refusal
before the keystroke under test could meet it.

The guard now covers anything the shell does to the controller, not only
a write, and an empty delta with `baseOffset < 0` is not a caret move.
The two symptoms — a spurious `CaretMoved` and a refusal landing on the
wrong command — had one cause.

## Proving each permanent failure can fail

Each of the seven claims was checked by breaking the production line it
guards, watching the test go red, and restoring. The mutation was
applied to `mobile/lib/notes/editor/open_note_editor.dart` in every
case. Nine mutations for seven failures: the composition claim and the
anchor claim each have two halves that can break independently.

One mutation had to be rewritten. `if (anchorId == null || true)` for the
caret claim did not compile, so the test failed at load rather than at
its assertion, which proves nothing. It was replaced with the defect the
plan's D3 option D actually describes — the shell keeping the field's own
offset across a remote edit — which fails on the assertion.

```text
=== 1 the field and the core disagree and never reconverge
    mutation: _afterRefusal sets no reconcile for anything but NoteNotOpen
    test: the field ends up showing what Command.note answers
  Expected: ''
  Actual: 'x'
  Which: is not the empty string
  test/notes/editor/open_note_editor_test.dart 25:31

=== 2 an edit refused while the field already shows it
    mutation: _show updates _shown but never calls body.writeValue
    test: the refused character is taken off the field
  Expected: 'milk'
  Actual: 'milk!'
  Which: is too long with unexpected trailing characters:
  !
  test/notes/editor/open_note_editor_test.dart 41:31

=== 3 a late answer rewinds the field over newer keystrokes
    mutation: the generation guard compares against generation - 1
    test: a late answer does not rewind the field over newer keystrokes
  Expected: 'abc'
  Actual: an empty string
  Which: is missing all expected characters:
  abc
  test/notes/editor/open_note_editor_test.dart 71:31

=== 4 a session that cannot be reopened after NoteNotOpen
    mutation: every refusal becomes ReconcileReason.refused
    test: a session that is not open is reopened rather than wedging
  Expected: <2>
  Actual: <1>
  Which: is not equal
  test/notes/editor/open_note_editor_test.dart 91:23

=== 5a a composition destroyed by a remote edit
    mutation: _reconcileWhenReady no longer asks whether the body is composing
    test: a remote edit changes no value while composing is open
  Expected: 'abc'
  Actual: 'xyzabc'
  Which: differs at offset 0:
    abc
    xyzabc
    ^
  test/notes/editor/open_note_editor_test.dart 120:31

=== 5b the held reconcile is never applied once the region collapses
    mutation: an empty delta no longer calls _reconcileWhenReady
    test: the held reconcile is applied once the region collapses
  Expected: 'xyzabc'
  Actual: 'abc'
  Which: differs at offset 0:
    xyzabc
    abc
    ^
  test/notes/editor/open_note_editor_test.dart 144:31

=== 6a the caret slides under somebody else's insertion
    mutation: _show ignores the resolved caret and keeps the field's offset
    test: the caret lands where ResolveCaret says, not where it was
  Expected: <12>
  Actual: <8>
  Which: is not equal
  test/notes/editor/open_note_editor_test.dart 164:45

=== 6b no anchor is held before a remote edit can land
    mutation: _holdCaret returns without sending
    test: an anchor is held after every one of them
  Expected: <2>
  Actual: <0>
  Which: is not equal
  test/notes/editor/open_note_editor_test.dart 208:34

=== 7 a leaked session
    mutation: leave() sends CloseNote only when it is discarding
    test: leaving the screen closes the session
  Expected: <1>
  Actual: <0>
  Which: is not equal
  test/notes/editor/open_note_editor_test.dart 174:71
```

After restoring every mutation: `fvm flutter analyze` clean,
`fvm flutter test` green.

## One shared file took a line the plan did not name

`mobile/lib/main.dart`'s probe entry is `V8`, and the plan lists it. What
the plan did not name is its consequence: `cairn arch check` then reports
`app → editor` as an undeclared edge, because `may_depend_on` is written
on the slice that does the reaching. So `mobile/doc/slices/app/meta.yml`
gained one `may_depend_on` entry, with the screen as the port.

Any sibling unit whose probe entry pushes a screen will need the same
edit to the same file, so it is a rebase point the plan's "five branches
meet at rebase" paragraph does not list.

## Why the mark controls carry no on-state

The plan's screen sketch has `B I U` beside `H1 H2 Aa`, and the
frontend draws an active fill on all of them. Here the headings do and
the marks do not.

A line's heading is on the `Note` the core hands over, so it can be
drawn exactly. Whether a mark is on cannot be: over a range it is
derivable from the runs, but under a caret it is the **session's pending
toggle**, which is the session's and never crosses the bridge — there is
no command for `mark_is_on` on `core_editor.dart`, and adding one is a
change in `F110`'s files. A control that is right over a selection and
guessing under a caret is worse than one that is quiet, and deriving it
in Dart would be exactly the rule `ADR-0038` r4 keeps out of the shell.

Written up on `mobile/doc/architecture/editor.md`, where a reader who
expects the fill will look.

## Where the work ended

The Dart gate. The six composing, autocorrect, emoji, remote-edit,
second-keyboard and CJK checks need a physical handset and an APK built
from a checkout that has a core build; neither is in this worktree, and
no Rust was compiled here. They are listed unanswered in `50-result.md`
for the maintainer.
