# Log

## Assumptions, checked at b8eebf11 (B125 landed)

- `presence.acknowledge` is called only from `copy_review_screen.dart`:
  held (grep over `mobile/lib`: three calls, all in that file).
- `refusalSentenceFor` is shared with `sync_screen.dart` and
  `set_aside_card.dart`: held; its words are not changed here.
- The Analysis line numbers in the screen, the presence and `sync.md`
  held. The two tests to rewrite moved: 656 and 957, not 612 and 913
  (B125 added tests above them).
- "The `_World`'s `_acknowledge` already refuses `NoSuchNotice` for a
  copy its `notices` no longer holds": held. But its
  `refusingAcknowledge: true` refused `NoSuchNotice` while `notices`
  still held the copy, which the core never does
  (`application/rows.rs` `acknowledge_notice`). It is now a
  `Failure?` for the other refusals; a gone notice is modelled by
  taking it out of `notices`, so the presence's re-read sees the same
  core the refusal came from.
- The core refuses `AcknowledgeNotice` with `SignedOut` too
  (`application.rs`: `AccountError::SignedOut` -> `Failure::SignedOut`),
  so that is the "other refusal" the tests use.

## During

- *Keep the note* over a copy deleted for good never reaches this
  arm: its `Trash` is refused `NoSuchNote` first and says-and-stays.
  B124's description already names that path (its line "Trash(copy) ->
  NoSuchNote"), so it is left to B124, per the Boundaries.
- The "other refusal" and "gone core" tests pass on the base too: they
  guard against the new arm catching more than `NoSuchNotice`, not the
  fix itself. The six tests of the fix fail on the base.

Lead, review round 1: exit accept, 0 findings, no RFC; the reviewer ran its own mutations and checked the fakes against the core. Rebased by the lead onto main a9ad5609 (clean; sync.md hunks apart): tip 08302a20; mobile gate re-run by the lead: format 0 changed, analyze clean, fvm flutter test +1788 passed, arch check clean.
