# Result

## Commit

Tip 48c5f449 on b8eebf11; rebased by the lead onto main a9ad5609 as 08302a20.

On branch `fix/B123-close-copy-review-already-dealt-with`, committed by
this session under the lead's passed-on permission (the brief took over
the commit, `roady task start` and `roady task review`; the status is
the lead's to move).

```text
fix(sync): close the copy review when the copy was already dealt with

A copy review answered after its notice ended elsewhere said "This copy
has already been dealt with." and stayed open, with every button
refusing the same way, and the banner kept offering the copy: the
presence re-read the notices only after a command that succeeded.

Now NoSuchNotice from any way out closes the review and says the
sentence on the page beneath, also after back. Keep the note whose
trash landed counts as done and keeps its Undo. The presence re-reads
the notices whatever the command answered. Other refusals and a core
that does not answer still say their sentence and leave the review open.

Closes B123
```

## Summary

- `CopyReviewScreen._finish` has a `NoSuchNotice` arm ahead of every
  other: pop if still mounted, then say `refusalSentenceFor` on the
  messenger read before the await (V1).
- *Keep the note* catches `NoSuchNotice` from its acknowledgement only,
  after its `Trash` landed, and ends as a normal *Keep the note*:
  "Copy moved to trash" with Undo (V3).
- `SyncPresence.acknowledge` and `keepCopyContent` re-read the notices
  in a `finally` (V2). *Got it* and *Dismiss this notice* go through the
  same arm (V4).
- Every other refusal and a core that does not answer keep say-and-stay.

## Acceptance Criteria

Base check: the branch's `copy_notice_test.dart` run with
`copy_review_screen.dart` and `sync_presence.dart` put back to
b8eebf11 fails 6 tests (the five below and the after-back one), each
at "Found 1 widget with type CopyReviewScreen" where none was expected;
on the branch all 56 in the file pass.

| Criterion | Evidence |
| --- | --- |
| Each way out (*Keep both*, *Keep the copy*, *Keep the note*, *Got it*, *Dismiss this notice*) with `NoSuchNotice` pops the review, and the banner drops the copy | Five tests `<way> over a notice already dealt with elsewhere closes the review, says so, and leaves the banner`: list with the banner, Review, notice taken out of the fake core, tap. Each checks the review is gone, the banner sentence is gone and `presence.notices` is empty. All five fail on the base, pass on the branch |
| The page beneath says the `NoSuchNotice` sentence, except *Keep the note* whose trash landed says what *Keep the note* says | Same five tests: four find "This copy has already been dealt with.", *Keep the note* finds "Copy moved to trash" and Undo. `a notice found already dealt with after the review was left is said on the page beneath` holds the reply, pops, releases: the sentence is said after back. Fails on the base |
| Other refusals and a gone core say their sentence and leave the review open, buttons live | `an acknowledgement refused for another reason is said, and the review stays with its ways out live` (`SignedOut`) and `a core that does not answer the acknowledgement is said, and the review stays with its ways out live`: sentence found, review found, *Keep both* has an `onPressed`. They pass on both trees: they guard the arm against catching too much |
| The two old tests are rewritten, not deleted | 'a refused acknowledgement is said, and the screen stays' became the five-way table plus the `SignedOut` test; 'a notice already dealt with is said, and the screen stays' became the after-back test. Both stand where they were (`git show 48c5f449 -- mobile/test`) |
| `fvm flutter analyze` and `fvm flutter test` are clean | analyze: "No issues found!"; test: "+1776: All tests passed!" |

## Changes

- `mobile/lib/sync/copy_review_screen.dart` — the `NoSuchNotice` arm
  (`_leaveDealtWith`), *Keep the note*'s `_acknowledgeUnlessGone`, the
  class and `_finish` doc comments.
- `mobile/lib/sync/sync_presence.dart` — `acknowledge` and
  `keepCopyContent` re-read the notices in a `finally`; doc comments.
- `mobile/test/sync/copy_notice_test.dart` — the two tests named in the
  criteria rewritten (see below), two new say-and-stay tests, and the
  test world's `refusingAcknowledge` is now a `Failure?` for refusals the
  core gives whatever the notices hold (`SignedOut`), plus
  `goneOnAcknowledge`. A gone notice is modelled by taking it out of
  `notices`, which is the only case the core answers `NoSuchNotice`; the
  old `refusingAcknowledge: true` refused it while the notice was still
  held, which the core never does.
- `mobile/doc/architecture/sync.md` — the copy review's refusal
  paragraph gains the `NoSuchNotice` row, *Keep the note*'s exception
  and the presence's re-read.

## Tests

From `mobile/`, at 48c5f449:

- `fvm dart format .` — 0 changed
- `fvm flutter analyze` — No issues found
- `fvm flutter test` — 1776 passed, none failed
- `cairn arch check` — no findings

## Documentation

`mobile/doc/architecture/sync.md`, as above. No ADR: the behaviour
follows from the root rule (never fail silently) and ADR-0027's
outcomes; nothing new was settled.

## Device check

None needed: the plan names no device step and every path is reachable
with the fake core.

## Follow-up

None filed. B124 replaces `_acknowledgeUnlessGone` with its core
command; the uniform `_finish` arm then covers *Keep the note* too.
