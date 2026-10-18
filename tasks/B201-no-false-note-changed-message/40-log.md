- 2026-10-18 lead: prepared under a lead; ready, no signal. Waits for B200 to land.
- 2026-10-18 lead: B200 landed (cd8aa6e1). Executor starts in its own worktree from cd8aa6e1.

## Execution

Branch `fix/B201-no-false-note-changed-message`, cut from `cd8aa6e1`.

### The plan's assumptions, against cd8aa6e1

| Assumption | Held? | What showed it |
|---|---|---|
| B200 landed; banner with Copy and Dismiss; today's sentence | yes | `say_why_disabled.dart`: `_offer` shows a `MaterialBanner` with Copy and Dismiss; `_couldNotBePlaced` holds today's words |
| `takeUnplacedTyping` has one caller in `lib/` | yes | grep: `note_editor_screen.dart` `_sayWhatCouldNotBePlaced` only |
| `sayTypingCouldNotBePlaced` has that one caller | yes | same grep |
| `_resentAgainst` set and read only in `_burstSentAgain` | yes | grep: the field, one read, one write, both in `_burstSentAgain` |
| The sentence appears only in `say_why_disabled.dart` and the screen test's `_couldNotBePlaced` | yes | grep "changed while you typed" over `lib/`, `test/`, `tool/` |
| `_Note` refuses one edit, reads hand over view 0 | yes | `_Note._edited`, `noteSaying`'s `view = 0` default |
| The core gives no view out twice | yes | `editor.rs`: `Editors.floor`, raised past every retired log |

Line numbers moved with B200; every passage was found by its words.

### Base

`fvm flutter test` at cd8aa6e1: 2409 passed.

The two new screen tests, run against the base code: both red,
"Found 0 widgets with text 'What you typed last could not be
placed.'" (the base said the moved sentence). The editor test file
does not compile at the base: `UnplacedTyping` does not exist there.

### Staging the bound

- Screen: `_Note.refusesTheNextEdits(failure, count:)` refuses the
  burst and its resend; every read hands over view 0, so the second
  read names the view the resend was refused for. The helper
  `_refusesItsOwnView` says in its doc that this is a core defect.
  `test/support/` is untouched.
- Editor: `_Core.refusesTheNextEdit` gains `movingTheBodyTo`, so the
  "both hold" case (the bound's view, the text moved) can be staged:
  the body moves when the resend is refused, under the same view.

### Mutations (each on the finished change, then reverted)

| # | Mutation | Red | File |
|---|---|---|---|
| 1 | `noteMoved: true` in `_burstSentAgain` (today's behaviour) | editor "a resend refused again … over a note that did not move"; both screen bound tests | `B201-mutation1.txt`: 3 failed |
| 2 | `noteMoved: note.view != _resentAgainst` (split by the view, not the text) | editor "… the text moved meanwhile, hands what was typed over as moved" only | `B201-mutation2.txt`: 1 failed |
| 3 | `_offer(…, sentence: _noteChanged)` (the banner ignores the split) | screen "only that it could not be placed is said … Copy …" only | `B201-mutation3.txt`: 1 failed |

Mutation 3 leaves the delete-only bound test green: that path is the
snack bar, which mutation 1 covers.

No dead ends; the plan held as written.

Committed on the task branch under the lead's permission: tip
`403dc00c`. Gates on it: format 0 changed, analyze no issues,
`fvm flutter test` 2412 passed, `cairn arch check` no findings.
