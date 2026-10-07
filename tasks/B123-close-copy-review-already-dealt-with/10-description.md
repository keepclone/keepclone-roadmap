# Close the copy review when the copy was already dealt with

# Abstract

The copy review is the screen that asks what to do with a copy the app
kept after a sync conflict. When the person answers it after the copy's
notice is already gone (answered elsewhere, or the copy deleted for
good), it says "This copy has already been dealt with." and stays open,
and every button refuses the same way, so its only ways out are dead.
The notes list's banner also keeps offering the copy.

# Context

Found during `F127`'s preparation on 2026-09-24. Shipped behaviour,
older than `F127`, which keeps it on purpose (its plan's V11:
"`NoSuchNotice` keeps `_finish`'s say-and-stay ... the stale screen is
filed as a finding").

```yaml
mobile, at 1e2fb38:
  lib/sync/copy_review_screen.dart:
    210-220: _acknowledge / _deleteTheCopy both end in
             presence.acknowledge(copyId)
    222-247: _finish - CoreRefused -> _acting = false, snackbar with
             refusalSentenceFor(failure), return; the screen stays and
             its buttons are live again
  lib/sync/sync_words.dart:214:
    Failure_NoSuchNotice() => 'This copy has already been dealt with.'
  lib/sync/sync_presence.dart:113-119 acknowledge:
    await core.acknowledgeNotice(copyId);   # throws CoreRefused
    await readNotices();                    # never reached
    -> the presence's notices, and so the banner, still hold the copy
test/sync/copy_notice_test.dart:498-516:
  'a refused acknowledgement is said, and the screen stays' - pins the
  current behaviour; the fix changes this test
```

The refusal is a fact, not a failure: the thing the screen exists to
close is already closed. Staying open offers nothing a person can do.

## Decided (defaults under a lead, open to veto in `30-plan.md`)

- On `NoSuchNotice` the review closes and "This copy has already been
  dealt with." is said on the page beneath, also after back. The other
  refusals and a gone core keep the say-and-stay.
- The presence re-reads the notices whatever the command answered; it
  owns the banner's list.
- *Keep the note* sends `Trash` first: where that landed and the
  acknowledgement answers `NoSuchNotice`, what was asked holds, so it
  closes as a normal *Keep the note* ("Copy moved to trash", Undo).
- *Got it* and *Dismiss this notice* are covered too. A purge forgets
  the copy's notice, so *Dismiss* over a purged copy always met this
  refusal.

# Goal

A `NoSuchNotice` from any of the review's outcomes closes the review
and takes the notice off the banner; nothing is left offering a notice
the core no longer holds.

# Acceptance Criteria

- For each way out the review offers (*Keep both*, *Keep the copy*,
  *Keep the note*, *Got it*, *Dismiss this notice*): with the core
  refusing `NoSuchNotice`, the tap pops the review, and the list's
  banner no longer shows the copy.
- What is said on the page beneath is the `NoSuchNotice` sentence,
  except after a *Keep the note* whose trash landed, which says what a
  *Keep the note* says.
- Any other refusal, and a core that is gone, still say their sentence
  and leave the review open with its buttons live.
- `copy_notice_test.dart`'s 'a refused acknowledgement is said, and the
  screen stays' and 'a notice already dealt with is said, and the
  screen stays' are rewritten to the new behaviour, not deleted.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `mobile/lib/sync/copy_review_screen.dart:210-247` (at 1e2fb38)
- `mobile/lib/sync/sync_presence.dart:113-119`
- `mobile/lib/sync/sync_words.dart:214`
- `mobile/test/sync/copy_notice_test.dart:498-516`
- `F127`'s `30-plan.md` V11
- Source: `F127`'s preparation, 2026-09-24
