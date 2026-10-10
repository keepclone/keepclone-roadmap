# Result — T082

## Commit

Committed by the executor under the lead's permission, on branch
`test/T082-editor-closes-a-note-once`, at `052267e9`:

```text
test(editor): pin that a note's session is closed once, however it ends

The flag that sends CloseNote once had no test: removing it left the
suite green. A second CloseNote matters because the core keeps no count
of sessions and would close one another screen opened on the note.
Two tests end the editor twice, leave then trash and two overlapping
trashes, and count one CloseNote.

Closes T082
```

Steps the lead's brief took over: `roady task start`, `roady task
review` and the store commit are the lead's; the commit in the worked
repository was made here, with the lead's permission.

## Summary

Two tests in `open_note_editor_test.dart`, group "the session is
closed exactly once, whatever ends the screen". Both drive
`OpenNoteEditor` (the class holding the note's session) on the file's
own fake and count the `CloseNote` commands sent. No product code
changed.

## Acceptance Criteria

```yaml
- criterion: a test ends the editor twice (leave() then trashIt(), and
    trashIt() twice) and asserts one CloseNote on the fake core
  evidence: >-
    "trashing after leaving does not close it again" awaits leave(),
    then trashIt(). "trashing twice before either answers closes it
    once" starts two trashIt() calls before awaiting either. Both check
    _closes(core) equals 1. Green: test file +175, all passed
- criterion: with the guard at _closeSession removed the test fails
  evidence: >-
    Guard removed (lines 602-604), whole suite run: 2245 passed, 2
    failed, both new tests and no other:
      trashing after leaving does not close it again [E]
        Expected: <1>  Actual: <2>
        open_note_editor_test.dart 468:28
      trashing twice before either answers closes it once [E]
        Expected: <1>  Actual: <2>
        open_note_editor_test.dart 481:28
    Second mutation (guard kept, _sessionClosed set after closeNote
    answers), test file run: 174 passed, 1 failed:
      trashing twice before either answers closes it once [E]
        Expected: <1>  Actual: <2>
        open_note_editor_test.dart 481:28
    Both mutations undone; git status shows only the test file
- criterion: the mobile gate is clean
  evidence: >-
    fvm dart format . : 263 files, 0 changed. fvm flutter analyze: No
    issues found. fvm flutter test: +2247, all passed (base has 2245;
    the two new ones)
```

## Changes

```yaml
mobile/test/notes/editor/open_note_editor_test.dart: two tests at the
  end of the group at line 400, with one comment line giving the reason
  a second CloseNote matters (the core keeps no count of sessions)
```

## Tests

```yaml
- cd mobile && fvm dart format .        # 0 changed
- cd mobile && fvm flutter analyze      # no issues
- cd mobile && fvm flutter test         # +2247, all passed
- two mutation runs by hand, above
```

## Documentation

None, as V5 says: `mobile/doc/architecture/editor.md` already states
the session is closed exactly once.

## Follow-up

None.
