# Log — B121

Branch `fix/B121-whitespace-is-not-content`, cut from `main` at
`63f37ef`.

## Baseline, at 63f37ef

```text
fvm dart format .     Formatted 215 files (0 changed)
fvm flutter analyze   No issues found!
fvm flutter test      02:55 +1524: All tests passed!
grep "_shown.isEmpty && _shownTitle.isEmpty"
                      324:  bool get _holdsNoWords => _shown.isEmpty && _shownTitle.isEmpty;
git diff --stat 63f37ef -- core/ mobile/packages/ frontend/ ...screen.dart
                      (empty)
```

A first baseline run showed `+1529 -2`: it was started while the new
tests were being written and picked two of them up. The clean run
above is the suite with the tests parked in a commit off the tree.

## Red at 63f37ef, before the fix

The three files, with the new tests and `checklist_editor_test.dart`'s
`_Core` refusing a `Note` read once `CloseNote` was sent:

```text
open_note_editor_test.dart: whitespace is no word on the way out a new note whose body is only whitespace is discarded [E]
  Expected: true
  Actual: <false>
open_note_editor_test.dart: whitespace is no word on the way out a new note whose title is only spaces is discarded [E]
  Expected: true
  Actual: <false>
checklist_editor_test.dart: a new checklist whose rows are empty or spaces, one ticked, is discarded on the way out [E]
  Expected: true
  Actual: <false>
note_pictures_test.dart: backing out of a note this screen made one given only spaces and a newline is discarded, and says so [E]
  Expected: <1>
  Actual: <0>
00:16 +123 -4: Some tests failed.
```

The guards (a visible character, a marker alone, a note not made here,
whitespace with a picture, the screen's picture case) were green, as
the plan has them. Every existing test in `checklist_editor_test.dart`
stayed green under the refusing `_Core`: none of them reads after
`CloseNote`, so the plan's first risk did not occur.

## The marker

The deviation the lead allowed was not taken. `Line` carries spans, a
heading, `checked` and `indented` and nothing that says a leading `• `
is a marker; recognising one is the core's rule (`document.md` D4:
`• `, `* `, `- `, `N. ` after leading spaces, never while boxes show),
and `OpenNoteEditor`'s own doc says it "never decides what a list
marker is". Treating `• ` as no word would copy that grammar into the
shell. The plan's default stands, and the guard test records it.

## Mutation

```text
getter back to `_shown.isEmpty && _shownTitle.isEmpty` (the three files):
  the same four tests [E]; 00:15 +123 -4: Some tests failed.
body trimmed, title not (`_shownTitle.isEmpty`), open_note_editor_test:
  a new note whose title is only spaces is discarded [E]
  00:00 +89 -1: Some tests failed.
```

Both restored; the three files at the fix: `00:14 +127: All tests
passed!`.

## Done gate, at 84cda22

```text
fvm dart format .     Formatted 215 files (0 changed)
fvm flutter analyze   No issues found! (ran in 12.1s)
fvm flutter test      02:25 +1534: All tests passed!   (1524 + 10 new)
grep "_shown.isEmpty && _shownTitle.isEmpty"            (nothing)
git diff --stat 63f37ef -- core/ mobile/packages/ frontend/ \
  mobile/lib/notes/editor/note_editor_screen.dart        (empty)
```

## Review round 1

The lead accepted with one guard and two nits.

- **Guard.** The words were judged from the fields and the pictures
  from the read. A new note whose fields show only whitespace while
  the core still holds a character was therefore trashed. That happens
  after a refused delete whose reconcile `_closed` stopped, or when
  another device's text has not been drawn yet. The read that the
  wordless branch already takes now also checks the read's title and
  `bodyTextOf`, trimmed. `_holdsNoPicture` is renamed
  `_readHoldsNothing`; only its return expression changed. Its wait
  and its refusal branch (B141's) are as they were, and so is the
  order of `leave()`. This goes past the plan's "_holdsNoPicture
  untouched" on the lead's instruction.
  - Test: the fields hold whitespace, then the fake's body or its
    title gets a character. Two cases, and the note is kept in both.
  - Mutation, returning `note.attachments.isEmpty` alone:
    `... while the core holds a character is kept (title " ") [E]`,
    `... (title " a") [E]`, `00:00 +90 -2: Some tests failed.`
- **Nits.** `editor.md` is reflowed to 80 columns. The test's no-break
  space is now the escape ` `: the Edit tool had written the
  character itself.
- The review changes are folded into the fix commit, so `Closes B121`
  stays on the tip only. The branch is rebased onto `2b5d1bd`.

The gate at the rebased tip `737b551`:

```text
fvm dart format .     Formatted 215 files (0 changed)
fvm flutter analyze   No issues found! (ran in 4.4s)
fvm flutter test      02:29 +1539: All tests passed!
grep "_shown.isEmpty && _shownTitle.isEmpty"            (nothing)
git diff --stat 2b5d1bd -- core/ mobile/packages/ frontend/ \
  mobile/lib/notes/editor/note_editor_screen.dart        (empty)
```

## Lead, before accept
- The lead rebased the branch onto 8c3fac5 (B143 core, B138 sync screen) in agent1: 8e5a058 -> 737b551, no conflict; neither touched the editor's files, so the gate at 8e5a058 stands.
