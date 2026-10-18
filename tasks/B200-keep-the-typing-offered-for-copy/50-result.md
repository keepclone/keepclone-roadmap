# B200 result

Branch `fix/B200-keep-the-offered-typing-until-copied`, cut from
`08e5928e`, tip `c8644882`.

## Commit

Committed on the task branch under the lead's permission (two commits):

```text
6f7eaa99 fix(editor): keep the typing offered for copy until the person copies it
c8644882 test(editor): pin a late Copy and a return inside a handed-over run
```

The first carries `Closes B200`; the second names B200 in its body.

Steps the lead took over: the status changes (`in-progress` was set by
the lead; `roady task review` is the lead's), and the store commit of
this directory, which the executor made with `git commit` limited to it.

## Summary

The typing that could not be placed is offered in a `MaterialBanner`
on the app's messenger, with Copy and Dismiss, instead of a snack bar.
No sentence in the app removes a messenger banner, so the trash notice,
the lock sentence or any other later sentence no longer takes the
typing away. Copy closes the banner only once the clipboard took the
typing. Each banner closes once, so a late close cannot take the offer
queued behind it. Copy hands over one line per place the typing was
typed at. Look first at `_offer` and `_copy` in `say_why_disabled.dart`
and at `_typedIn` in `open_note_editor.dart`.

## Acceptance Criteria

| Criterion | Evidence | What it showed |
|---|---|---|
| A later sentence leaves the offer; Copy still copies | screen tests "the trash said after it leaves the offer…" and "the lock said after it…" | Red at the base (no "Copy" after the trash or lock sentence); green now, clipboard `[' an']` |
| The offer stays after the editor closes, until Copy or Dismiss | screen test "the offer stays over the screen beneath once the editor closes…" | Sentence found after `pageBack` with no `NoteEditorScreen`; Copy there gives `[' an']`. Green at the base too: the snack bar also stayed, until another sentence replaced it (row above) |
| Copy copies and its offer goes; Dismiss copies nothing; neither takes a second offer | "Copy hands the typing over and the offer goes", "Dismiss takes the offer away…", "a second offer waits behind the first, and Copy / Dismiss of the first leaves it", "a Copy the clipboard answers after Dismiss has closed its offer leaves the second offer" | Red at the base (no Dismiss; the second offer replaced the first). Mutation 2 (Dismiss clears every banner) and mutation 3 (no once-guard: Flutter's assert at scaffold.dart:521) each turn one red |
| A clipboard that refuses leaves the typing within reach | "a clipboard that refuses the typing leaves the offer, and Copy again hands it over" | Red at the base (the sentence went with its action). Mutation 1 (close at the tap) turns it red |
| One line per place; a run is one line | editor tests: checklist rows 0 and 2 give `'!\n!'`; "!" at the end then "X" at 0 give `'!\nX'`; an emoji run gives `' 😀!'`; a run with a return gives `'!\nx'`; existing `' an'`, `'he'`, `'!\n?'` unchanged | The first two red at the base (`'!!'`, `'!X'`). Mutation 4 (units, not scalars) and mutation 5 (a return opens a new place) each turn one red |
| A burst that only deleted is said as today | existing "a burst that only deleted is said without Copy" (screen) and "…hands over nothing to copy" (editor), unchanged and green | Still a snack bar with no Copy |
| editor.md says what is true | "it is not:" entry and the paragraph now headed "The typing stays offered until the person copies or dismisses it" | Read after the change: banner, Copy and Dismiss, the queue, the once-close, one line per place |
| Mobile gate clean | `fvm dart format .`: 0 changed; `fvm flutter analyze`: no issues; `fvm flutter test`: 2406 passed (2393 at the base); `cairn arch check`: no findings | All four clean on `c8644882` |

The mutations, their outputs and the base-red run are in `40-log.md`.

## Changes

```yaml
mobile/lib/notes/editor/widgets/say_why_disabled.dart:
  sayTypingCouldNotBePlaced shows the banner when there is typing, the
  snack bar without Copy when there is none; _offer holds the banner's
  once-close; _copy calls back only once the clipboard answered. The
  sentence's words are unchanged (one constant now)
mobile/lib/notes/editor/open_note_editor.dart:
  _typedIn returns one line per place, the end counted in scalars;
  _insertedBy reads what an operation typed; takeUnplacedTyping's doc
mobile/lib/notes/editor/note_editor_screen.dart:
  _sayWhatCouldNotBePlaced's doc comment only
mobile/doc/architecture/editor.md:
  the "it is not:" entry, the offer's paragraph, and the trap's binds
  (say_why_disabled.dart added)
mobile/test/notes/editor/note_editor_screen_test.dart:
  9 tests in the offer's group; helpers _offersWhatWasTyped,
  _offersMoreThatWasTyped, _clipboardRefusingOnce; _clipboardOf takes
  answersAfter
mobile/test/notes/editor/open_note_editor_test.dart:
  4 tests in "a keystroke refused for a view the core no longer holds
  is kept"
```

Boundaries kept: none of the 16 `removeCurrentSnackBar` call sites is
edited; `_burstSentAgain` is unchanged; `takeUnplacedTyping` stays
take-once; nothing under `core/`, `mobile/packages/` or
`mobile/lib/core/`; no other slice; the log line carries no typing (it
logs the exception, as before); B201's case is untouched.

## Tests

- `fvm flutter test`: 2406 passed, 0 failed (base 2393; +13).
- `fvm flutter analyze`: no issues. `fvm dart format .`: 0 changed.
- `cairn arch check`: no findings.
- Not run: no device check; the plan names none.

## Documentation

`mobile/doc/architecture/editor.md` as above. No ADR changes: the task
makes ADR-0043 r6 true and decides nothing beyond the plan's defaults.

## Follow-up

None filed.

Noticed:
- A Copy the clipboard answers after Dismiss still puts the typing on
  the clipboard. Harmless: it is the person's own typing, and they
  pressed Copy.

Tip after the rebase onto 7d7281fb: cd8aa6e1 (the same two commits; suites rerun green by the lead).
