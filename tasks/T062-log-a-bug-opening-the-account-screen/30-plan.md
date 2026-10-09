# Plan: T062

## Open to veto

| # | Default taken | Why | The other way |
|---|---|---|---|
| 1 | Log every route over the list, not only the account | One catch in `pausedDuring` serves the account, settings, the editor's pushes and the sync surfaces; they fail the same way | Account only: a special case beside three identical silent ones |
| 2 | Keep the sentence the person sees | `notes-list.md` documents it; the editor logs and says a sentence for an unexpected throw; silence after a tap is worse | Drop it and rethrow (the task's first wording): the person sees nothing happen |
| 3 | Log at the catch, in `OpenNotesView.pausedDuring` | The error exists only there; one line, no signature change | Move the catch into the screen's `_covered`: two files and a changed contract for the same line |
| 4 | `SEVERE`, the thrown object and its stack trace, a fixed message | The project's form for an unexpected throw (`attach_pictures.dart`, `note_pictures.dart`, the editor) | `WARNING`: reserved here for refusals the code expected |
| 5 | Sentences keep their words, "Try again" included | Wording of shared sentences is `T063`'s | Reword here |
| 6 | Drop the archive-comment half | `468176d1` removed the wrong sentence; what is there is true | — |

## Analysis

```yaml
mobile/lib/notes/list/open_notes_view.dart:
  pausedDuring (~253): pause; try elsewhere -> true; on Object -> false;
    finally resume. The catch keeps no binding: the error and its stack
    trace are gone from here on. No Logger in this file.
mobile/lib/notes/list/notes_list_screen.dart:
  _covered (~352): counts the cover around pausedDuring; answers its bool
  _runCovered (~340), _theAccount (~819), _theSettings (~825): say a
    sentence on false
mobile/lib/main.dart _theAccount, _theSettings: a plain Navigator.push
tests at 8d61bb13:
  test/notes/list/open_notes_view_test.dart: 'a route that throws still
    resumes the view, and says it threw' (the bool and the resume)
  test/notes/list/notes_list_selection_test.dart: 'an account route that
    throws leaves the view live' (the sentence and the live list);
    _pumpOver takes onAccount, not onSettings
log capture in tests: Logger.root.onRecord.listen(records.add), cancelled
  in a tear-down (attach_pictures_test.dart, open_note_editor_test.dart)
```

## Implementation Strategy

Bind the error and the stack trace in `pausedDuring`'s catch and log
them through a file-level `final _logger = Logger('OpenNotesView')`,
the convention in `mobile/CLAUDE.md` ("Logging"). The bool, the
`finally` and every caller stay as they are, so the four kinds of route
are covered by one line.

The message is fixed text, with no note id, title or route argument;
the thrown error goes in the record's `error` field and is written
through its `toString` (`mobile/CLAUDE.md`: no note text in a log).

Rejected: removing the catch or rethrowing. An error rethrown from
`_theAccount` leaves through an unawaited drawer tap as an uncaught
zone error. It reaches `logcat` through the engine, not through the
app's logger, and the person sees nothing open. It also contradicts
`notes-list.md`.

## Files to Modify

```yaml
mobile/lib/notes/list/open_notes_view.dart:
  the logger; the catch binds and logs; pausedDuring's doc comment says
  it logs what was thrown
mobile/test/notes/list/notes_list_selection_test.dart:
  the widget tests below, beside the account test that already throws
mobile/doc/architecture/notes-list.md:
  "The list pauses while another route is on top": a route that throws
  is logged as well as said
```

## Task Checklist

1. Check the assumptions under Definition of done against the tree.
2. Write the widget tests first and see the logging one fail.
3. Add the logger and the logging catch in `pausedDuring`; update its
   doc comment.
4. Update the paragraph in `notes-list.md`.
5. Run the product checks.

Claims the tests must prove, through `NotesListScreen` on the fake
core (the executor picks the mutation that shows each can fail):

- An account route that throws leaves exactly one `SEVERE` record
  whose error is the object thrown and which carries a stack trace;
  the sentence is still shown once.
- A route that is opened and left normally leaves no `SEVERE` record.
- The same holds for one route that is not the account (settings is
  the cheapest: `_pumpOver` gains an `onSettings`), so the log is
  shown to sit on the shared path and not on the account's.

## Boundaries

- Do not change `pausedDuring`'s signature or its `bool`, nor
  `_covered`, `_runCovered`, `_theAccount` or `_theSettings`: the
  screen's sentences and the sync slice's `RunCovered` depend on them.
- Do not touch the `finally` in `pausedDuring` or in `_covered`; they
  keep the list live and the labels read after a throw.
- Do not reword any sentence (`T063`).
- No `FlutterError.onError`, `PlatformDispatcher.onError` or zone
  handler in `main.dart`; app-wide uncaught errors are not this task.
- Nothing in `mobile/lib/main.dart` or `mobile/lib/auth/`.
- No new dependency: `package:logging` is already one.
- The log line names no note id, title, text or label.

## Definition of done

Product checks, from `mobile/`:

```bash
fvm dart format .
fvm flutter analyze
fvm flutter test
cairn arch check        # from the repository root
```

No device step.

Assumptions about the tree, to check before the first edit:

- `pausedDuring` is called only from `_covered` in
  `notes_list_screen.dart`, and its catch is the only place a route's
  throw is dropped.
- `open_notes_view.dart` has no logger yet; `package:logging` is in
  `mobile/pubspec.yaml`.
- `_archiveSelection`'s comment names only the ids.
- The unit test in `open_notes_view_test.dart` for a throwing route
  stays green unchanged.

## Shared with tasks in flight

- Nothing on mobile is in flight. `F134` is being prepared on the
  editor; it does not touch `mobile/lib/notes/list/`.
- `T111` (backlog) tests the list's "That screen could not be
  opened." sentence, in the same test area and through the same
  catch. Neither depends on the other; whichever lands second reuses
  the other's way of making a covered route throw.
- `T063` (backlog) owns the sentences' wording.

## Risks

- A test that listens on `Logger.root` without cancelling sees other
  tests' records: the claims would pass or fail for the wrong reason.
- Another catch upstream of `pausedDuring` (in a drawer tap handler)
  would mean the throw never reaches the logged line; the settings and
  account claims would show it.
