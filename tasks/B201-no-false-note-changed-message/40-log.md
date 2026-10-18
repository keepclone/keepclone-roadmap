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

## Review round 1 (2026-10-18, tip 403dc00c, base cd8aa6e1)

Exit: **back**, one finding. No signal.

Gate on 403dc00c, in the reviewer's own worktree:

```yaml
fvm dart format .:   267 files, 0 changed
fvm flutter analyze: no issues
fvm flutter test:    2412 passed
cairn arch check:    no findings
lines over 80:       none in the six changed files
```

Criteria:

| Criterion | Shown | By |
|---|---|---|
| The bound over an unmoved note says only the short sentence | yes | screen test "only that it could not be placed is said…": short text found, no text containing "changed"; red under exec 1 and exec 3 |
| Copy hands over what was typed; delete-only has no Copy | yes | clipboard `[' an']`; the delete-only bound test is red under exec 1 |
| The moved case keeps its sentence, every B152/B200 case | yes | moved group green; own B turns 5 of its tests red, the delete-only one included; exec 2 guards the both-hold case |
| The resend entry in editor.md says the bound's case | yes | read at the tip, editor.md 375-383: true to the code |
| The mobile gate is clean | yes | above |

Mutations, each run on the two editor test files, then reverted
(`git diff` empty after):

| # | Mutation | Red |
|---|---|---|
| exec 1 | `noteMoved: true` | the editor bound test and both screen bound tests (3) |
| exec 2 | `noteMoved: note.view != _resentAgainst` | the both-hold editor test only (1) |
| exec 3 | `_offer(…, sentence: _noteChanged)` | the screen bound test with Copy only (1) |
| own A | `takeUnplacedTyping` no longer clears `_unplaced` | 15, the editor bound test's second take among them |
| own B | the moved sentence gains a trailing space | 5 tests of the moved group, delete-only included |

Boundaries, checked at the tip: `_burstSentAgain`'s decisions are the
base's (only the record at 1156-1162 changes); `_typedIn` untouched;
the moved words are built from the short one and equal the base's
text; banner, Copy, Dismiss, the clipboard failure and the delete-only
snack bar are the base's, only the sentence passed in; the diff touches
six files under `mobile/lib/notes/editor/`, its tests and `editor.md`,
nothing under `core/`, `mobile/packages/`, `mobile/lib/core/` or
`test/support/`. ADR-0043 r6 ("says so and offers the typed text to
copy") holds with the short sentence. The fakes that stage the bound
and the both-hold case each say they stage a core defect.

`open_note_editor.dart`, base lines touched: 89 (typedef inserted
after), 281 (`_unplaced`), 418-426 (`takeUnplacedTyping` and its doc),
1119 (`_burstSentAgain`'s doc), 1147-1150 (the assignment). None of
B202's (1068-1072, 1123-1127, 1137-1139) or B203's (after 279 and 293, 956-1014)
hunks. `git merge-tree cd8aa6e1 403dc00c <branch>` gives no conflict
with either branch.

Findings:

1. `mobile/test/notes/editor/open_note_editor_test.dart:3301-3307`:
   `_moved` and `_unmoved` were put between `_Core`'s doc comment and
   `final class _Core`. The comment "The core a test writes, over the
   one shared fake. … holds what a test asks it to." now runs into
   `_moved`'s doc, so `_moved` is documented as the core a test writes
   and `_Core` has no doc. At the base (`git show
   cd8aa6e1:mobile/test/notes/editor/open_note_editor_test.dart`,
   3278-3282) the comment sits directly on `final class _Core`. Move the
   two helpers above `_Core`'s comment.
- 2026-10-18 lead: review round 1 at 403dc00c, exit back, 1 finding (two helpers placed between a doc comment and its class), reviewer ran its own probes. Executor fixes it for round 2.

## Review round 1

Finding 1: fixed. `_moved` and `_unmoved` now sit above `_Core`'s doc
comment, which is directly on `final class _Core` again, as at the
base. Amended into the task commit: tip `bf772074`. Gates on it:
format 0 changed, analyze no issues, `open_note_editor_test.dart` 178
passed, `fvm flutter test` 2412 passed.

## Review round 2 (2026-10-18, tip bf772074, base cd8aa6e1)

Exit: **accept**. No findings, no signal.

Finding 1 is closed. `git diff 403dc00c bf772074` changes one file,
`open_note_editor_test.dart`, with 4 lines added and 4 removed. The
change moves `_Core`'s doc comment from above `_moved` to directly on
`final class _Core`, as at the base. Nothing else changed. In the
reviewer's worktree, `open_note_editor_test.dart` gave 178 passed. The
round-1 gate and probes still hold, since the lib, doc and screen test
files are byte-equal to 403dc00c.
- 2026-10-18 lead: round 2 at bf772074, exit accept, 0 findings; reviewer ran its own probes both rounds. Rebased without conflict onto dd3a1423; mobile suites and cairn arch check rerun by the lead.
