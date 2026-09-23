# Count a refused picture transfer as a failed attempt in the sync status

# Abstract

A picture that never uploads leaves the sync status green. The status
reads whether the last attempt failed from `last_ending`, which only
the record pass and the flush write (`B091`). A transfer pass that
fails writes nothing there, so health stays `Healthy` while the note's
pictures stay `Owed`. The maintainer, 2026-09-23: "a person with a
photo that never uploads should not see a green status."

# Context

## What the code does now

In `core/crates/keepclone-core/src/application/sync.rs`, `transfer`:

- A local `Err` from `account.transfer_pass()` replies `Refused` and
  raises what the pass moved (`B092`). It calls no `record_refusal`,
  so `last_ending` is untouched.
- An `Ok` whose `TransferOutcome.ended` is `Unreachable` or
  `ServerUnavailable` replies `TransferFinished` with that outcome. It
  sets no ending either.

`last_attempt_failed` and `is_offline` in the same file read only
`last_ending`. `status.rs` feeds `last_attempt_failed` into
`health_of`. So nothing a transfer does reaches health.

`B092`'s review (its `40-log.md`, "B091's rule and a refused
transfer") found this consistent with B091's rule as written, and
noted that the word "pass" is used for both: the status page's heading
says "a pass or flush", while the same page calls the transfer "a
transfer pass".

## The rule this changes

ADR-0032's revision of 2026-09-14 says: "a transfer that fails never
changes health, because being offline is already said, a picture too
large is the tile's to say, and a full account is its own state."

That reasoning holds while a record pass fails the same way. It does
not hold when the record pass completes and only the transfer fails:
a local fault in the transfer, or a server that answers the record
calls and refuses the blob calls. Then nothing says it.

**This is a change of a recorded rule, so ADR-0032 needs a dated
revision.** The preparer decides its wording and scope. The two cases
that revision kept off health for their own reasons stay off it: a
picture too large (a 413, said on the tile, the viewer and the sync
screen) and a full account (its own broken state, ADR-0032's second
2026-09-14 revision).

## Open questions (for preparation)

1. Which transfer endings count as a failed attempt. The maintainer
   named: a local `Err`, and `Ok` with `Unreachable` or
   `ServerUnavailable`. Does `UpgradeRequired` or `SignedOut` from a
   transfer need anything, or do those already reach the account state
   another way?
2. How a record pass and a transfer combine. Today one slot,
   `last_ending`, holds the last record pass or flush. If a transfer
   writes the same slot, a completed record pass five seconds later
   turns health green again while the picture is still owed. Options:
   a second slot for the transfer, read with an "or"; or one slot that
   a completed record pass does not clear while a transfer's failure
   stands. The maintainer's sentence points at the first.
3. Whether a failed transfer counts toward "offline" (`is_offline`)
   when it was `Unreachable`, as a record pass does.
4. What clears it: the next transfer that ends `Completed`, and
   nothing else, is the obvious default.

## Related

- `U015` (how far a failure that never ends escalates) reads the same
  `status.rs`; a transfer that fails forever is a fourth case of the
  same kind once this lands. Not a dependency: `U015` is a decision,
  this is a fix.
- No message change is expected: `Status` already carries health, and
  the transfer's reply is unchanged.

# Goal

A transfer pass that fails counts as a failed attempt in the sync
status, so a device whose pictures cannot go up does not show a green
status, and ADR-0032 records the changed rule.

# Acceptance Criteria

- A transfer that ends in a local `Err` sets health to not `Healthy`;
  a core test in `keepclone-core/tests/application_sync.rs` pins it and
  is seen red against today's code.
- A transfer that ends `Ok` with `Unreachable` or `ServerUnavailable`
  does the same, pinned the same way.
- A completed record pass after a failed transfer does not turn health
  `Healthy` while that failure stands (per open question 2's answer).
- A transfer that then ends `Completed` clears it.
- A picture refused as too large, and a full account, still do not
  change health through this path.
- ADR-0032 has a dated revision stating the new rule; the status page
  in `core/doc/architecture/` (and `application-api.md`'s "The
  events" sentence that "a refused transfer is not an attempt
  `last_attempt_failed` reads") say the same.
- The core gates in `CLAUDE.md` are clean.

# Evidence

- `B092`'s `50-result.md` and the review in its `40-log.md`
- `B091`'s `50-result.md` (`last_ending`)
- `core/crates/keepclone-core/src/application/sync.rs`: `transfer`,
  `last_attempt_failed`, `record_refusal`
- `core/crates/keepclone-core/src/application/status.rs`: `health_of`,
  `attempt_failed`
- ADR-0032, revision 2026-09-14 (the first one)
- The maintainer's decision of 2026-09-23
