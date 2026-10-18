# B201 result

Branch `fix/B201-no-false-note-changed-message`, cut from `cd8aa6e1`,
tip `bf772074`.

## Commit

Committed on the task branch under the lead's permission (one commit):

```text
bf772074 fix(editor): do not say the note changed when it did not

Closes B201
```

Steps the lead took over: the status changes (`in-progress` was set by
the lead; `roady task review` is the lead's), and the store commit of
this directory, which the executor made with `git commit` limited to
it.

## Summary

The editor hands the screen one take-once record,
`UnplacedTyping = ({String typed, bool noteMoved})`, from
`takeUnplacedTyping`. `_burstSentAgain` sets `noteMoved: !stands`, so
the split reads only whether the text moved (veto row 2).
`sayTypingCouldNotBePlaced` picks the sentence from it: today's when
the note moved, "What you typed last could not be placed." when it did
not (row 1). Banner, Copy, Dismiss, the clipboard failure and the
delete-only snack bar are B200's, unchanged (row 4). Look first at the
assignment in `_burstSentAgain` and at `sayTypingCouldNotBePlaced`.

## Acceptance Criteria

| Criterion | Evidence | What it showed |
|---|---|---|
| The bound over an unmoved note is said as the short sentence alone; nothing claims the note changed | screen test "only that it could not be placed is said, nothing is sent a third time, and Copy …" (group "typing a core refuses again for the view it handed over, the note unmoved, …"); editor test "a resend refused again … handed over as typing over a note that did not move" | Red at the base (0 widgets with the short text). Green now: short sentence found, no text containing "changed", field shows "Buy milk", 2 edits sent, not 3. Mutation 1 (`noteMoved: true`) turns both red; mutation 3 (banner ignores the split) turns the screen test red |
| Copy still hands over what was typed; a delete-only burst has no Copy | same screen test: clipboard `[' an']`; screen test "a burst that only deleted is said without Copy" in the same group | Delete-only red at the base, green now; mutation 1 turns it red |
| A moved note keeps today's sentence, in every B152 and B200 case | the group "typing the note moved under is said, and handed over" (12 tests) and the editor's moved tests, now checking `noteMoved: true`; new editor test "… the text moved meanwhile, hands what was typed over as moved" (the both-hold case) | All green. Mutation 2 (split by the view, not the text) turns the both-hold test red, and only it |
| The resend trap says what the bound's case says | `mobile/doc/architecture/editor.md`, the entry "the read hands over the view the last resend named" | Read after the change: a core defect (ADR-0043 r4), nothing sent a third time, the read drawn, the short sentence with Copy and Dismiss where the text did not move, a snack bar without Copy for a delete-only burst, said as moved where the text moved |
| Mobile gate clean | on `bf772074`: `fvm dart format .` 0 changed; `fvm flutter analyze` no issues; `fvm flutter test` 2412 passed (2409 at the base); `cairn arch check` no findings | All clean |

The take-once claim: the extended bound test checks a second
`takeUnplacedTyping()` is null; B200's moved test does too. The
mutation outputs are named in `40-log.md`.

## Changes

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  typedef UnplacedTyping; _unplaced and takeUnplacedTyping carry it;
  _burstSentAgain sets noteMoved from !stands. Its decisions are
  unchanged. Docs of takeUnplacedTyping and _burstSentAgain name the
  bound's case
mobile/lib/notes/editor/widgets/say_why_disabled.dart:
  sayTypingCouldNotBePlaced takes noteMoved and picks the sentence;
  _offer takes the sentence. The moved words are unchanged (built
  from the short one)
mobile/lib/notes/editor/note_editor_screen.dart:
  _sayWhatCouldNotBePlaced passes noteMoved; its doc
mobile/doc/architecture/editor.md:
  the bound's entry in the resend trap
mobile/test/notes/editor/note_editor_screen_test.dart:
  a group of 2 tests for the bound; _Note.refusesTheNextEdits;
  _typingNotPlaced; _refusesItsOwnView (says it stages a core defect)
mobile/test/notes/editor/open_note_editor_test.dart:
  hand-over checks read the record (_moved, _unmoved); the bound test
  extended; one test for the both-hold case;
  _Core.refusesTheNextEdit takes movingTheBodyTo
```

Boundaries kept: `_burstSentAgain`'s decisions, `_typedIn`, the moved
words and B200's form are unchanged; nothing under `core/`,
`mobile/packages/`, `mobile/lib/core/` or `test/support/`; no other
slice or sentence; no log line added; no ADR change. B202's and B203's
passages (`_reconcileNow`, the lock/gone branch, the hold path) are not
touched.

## Tests

- `fvm flutter test`: 2412 passed, 0 failed (base 2409; +3).
- `fvm flutter analyze`: no issues. `fvm dart format .`: 0 changed.
- `cairn arch check`: no findings.
- Not run: no device check; the plan names none.

## Documentation

`mobile/doc/architecture/editor.md` as above. No ADR change: ADR-0043
r6 already allows the shorter sentence.

## Follow-up

None filed.

Tip after the rebase onto dd3a1423: 23fdf916 (the same change; suites rerun green by the lead).
