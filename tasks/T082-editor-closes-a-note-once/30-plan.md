# Plan — T082: the editor tells the core once that a note is closed

Read at main `adbb5139` (B128 landed). One test file changes; no
product code.

## Open to veto

| # | Default taken | Rejected alternative, and why |
|---|---|---|
| V1 | **The tests drive `OpenNoteEditor` (the class that holds the note's session), in `open_note_editor_test.dart`'s group "the session is closed exactly once, whatever ends the screen".** The promise is the class's doc, and the group already holds its neighbours. | A widget test through the screen: the screen asks `finishing` before it trashes, so a second end does not reach the class from there, and the test could not fail on the guard. |
| V2 | **The two ends the criteria name, and no third**: `leave()` then `trashIt()`, and `trashIt()` twice. `deleteForever()` goes through the same `_leaving` as `trashIt()`. | Also `leave()` then `deleteForever()`: a third test with no mutation only it catches. |
| V3 | **"`trashIt()` twice" is two calls started before either has answered**, as a second tap would be. A test that awaits the first also passes when the flag is set only after `CloseNote` answers; the overlapping one does not. | Sequential calls only: they miss that second mutation. |
| V4 | **The test's existing fake (`_Core` over `FakeCoreClient`) as it is.** The count is read off `commands`, which records a command before it is answered, so what the fake answers to a second `CloseNote` cannot change the count. The real core answers it `Done` (Context), so no fake should refuse it. | Wait for T083: it does not cover `CloseNote` in this fake, and nothing here needs a refusal. |
| V5 | **No doc changes.** `mobile/doc/architecture/editor.md`, "A session is closed by leaving, and by nothing else", already states "exactly once". The test carries the reason in one line: the core keeps no count of sessions, so a second `CloseNote` would close a session another screen opened on the note. | A sentence in editor.md: the reason is the core's and is written on `open_note` already. |
| V6 | **No dependency** on T061, T080 or T083 (Files to Modify says why). | `depends_on: T083`: same file, different group; a rebase, not an ordering. |

No question carries a signal: nothing ships, no data, no ADR touched.

## Analysis

```yaml
mobile/lib/notes/editor/open_note_editor.dart (adbb5139):
  210-212    _sessionClosed: "Whether CloseNote has been sent. Only
             _closeSession sets it." _left: the way out has begun
  483-528    leave(): returns false at once when _left is set; else
             sets it and ends in _closeSession
  590-607    _closeSession: sets _closed; returns if _sessionClosed;
             sets it before awaiting closeNote (602-605)
  2101-2125  trashIt / deleteForever -> _leaving: sets _left, never
             reads it, waits for a held pick, calls _closeSession,
             then sends the trash or the delete
  only callers of _closeSession: 520, 525 (leave), 2123 (_leaving)
mobile/test/notes/editor/open_note_editor_test.dart (adbb5139):
  400-455    the group; every second call there is leave(), which
             stops at _left before the guard
  3104-3105  _closes(core): CloseNote commands sent
  _opened(core), _settle(): open a drawn editor; let replies land
mobile/test/support/fake_core_client.dart:62-63: a command is added to
  `commands` when sent, before its answer
core, read only: a second CloseNote answers Done (application/
  editor.rs:192, account/notes.rs:406; no count, editor.rs:166-170)
```

## Implementation Strategy

Add two tests to the group named in V1. Each opens a note that is not
new (`_opened`), ends the editor twice, lets every reply land, and
checks one `CloseNote` was sent. Use the file's helpers; add none
unless a third use appears.

Claims the tests prove (the executor picks how):

```yaml
- after leave() has finished, trashIt() sends no second CloseNote
- two trashIt() calls, the second started before the first has
  answered, send one CloseNote between them
```

Mutations to run by hand, each turning a test red, said in the result:

```yaml
- remove the guard in _closeSession (the criterion)
- set _sessionClosed only after closeNote has answered (V3's case)
```

## Files to Modify

```yaml
mobile/test/notes/editor/open_note_editor_test.dart: two tests in the
  group at 400; nothing else in the file
```

Overlap with the tasks around it:

```yaml
T061 (executing): note_editor_screen.dart, note_editor_screen_test.dart,
  test/support/fake_core_client.dart (a default answer for its new
  batch commands), golden_path.dart. Not this file; its fake change
  does not touch how `commands` records
T080: notes_list_back_test.dart only
T083: rewrites this file's withholding order and other fakes; not the
  group at 400, not CloseNote here
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Write the two tests; run the file; green.
3. Run each mutation; see the named test red; undo it. Paste the
   failing line of each into the result.
4. Run the mobile gate.

## Boundaries

```yaml
- nothing under mobile/lib/ changes: not _closeSession, not _leaving,
  not leave(). Making _leaving return on _left would also pass the
  test and changes what a trash after back sends; not this task
- the existing tests in the group stay as they are
- test/support/ is not edited (T061 and T083 change it)
- no fake learns to refuse CloseNote (V4)
- no doc changes (V5)
```

## Definition of done

```yaml
product checks (doc/toolbox.md):
  - cd mobile && fvm dart format .
  - cd mobile && fvm flutter analyze
  - cd mobile && fvm flutter test
assumptions about the tree:
  - _closeSession is called only from leave() and _leaving
  - _sessionClosed is set only in _closeSession, before its await
  - no test in mobile/test/ turns red with the guard removed
  - _Core answers CloseNote and Trash for the open note without
    holding them back unless a test asks it to
```

## Risks

```yaml
- a test that awaits each call passes against the late-flag mutation;
  V3's red run is what shows the overlap is real
- T083 lands first and changes how _Core answers or holds replies:
  the tests rebase onto it; their claims do not change
```
