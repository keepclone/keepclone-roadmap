# Close the copy review, and drop its banner, when its notice is already gone

# Abstract

When a button in the copy review is pressed after the copy's notice is
already gone - answered on another path, or the copy deleted for
good - the core refuses with `NoSuchNotice`. The review says
`This copy has already been dealt with.` and stays open, and each of
its buttons refuses the same way when pressed again: a screen whose
only ways out are dead. The list's banner keeps offering the notice
too, because the refusal skips the re-read that would have dropped it.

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

## Suggested fix shape (not decided)

On `NoSuchNotice`: re-read the notices (so the banner drops the copy),
close the review, and say the sentence on the way out, or not. The
other refusals and a gone core keep the say-and-stay.

## Open questions

- Whether the sentence is still said once the screen closes, or the
  close alone says it.
- Whether the re-read belongs in `SyncPresence.acknowledge` (read in a
  `finally`, or on `NoSuchNotice` only) or in the screen. Preparation
  picks; the presence is the one that owns the banner's list.
- `F127`'s *Keep the copy* sends `KeepCopyContent`, which refuses
  `NoSuchNotice` first - it goes through the same path and gets the
  same answer.

# Goal

A `NoSuchNotice` from any of the review's outcomes closes the review
and takes the notice off the banner; nothing is left offering a notice
the core no longer holds.

# Acceptance Criteria

- For each outcome the review offers (*Keep both*, *Delete the copy*,
  and *Keep the copy* after `F127`): with the core refusing
  `NoSuchNotice`, the tap pops the review, and the list's banner no
  longer shows the copy.
- Any other refusal, and a core that is gone, still say their sentence
  and leave the review open with its buttons live.
- `copy_notice_test.dart`'s 'a refused acknowledgement is said, and the
  screen stays' is rewritten to the new behaviour, not deleted.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `mobile/lib/sync/copy_review_screen.dart:210-247` (at 1e2fb38)
- `mobile/lib/sync/sync_presence.dart:113-119`
- `mobile/lib/sync/sync_words.dart:214`
- `mobile/test/sync/copy_notice_test.dart:498-516`
- `F127`'s `30-plan.md` V11
- Source: `F127`'s preparation, 2026-09-24
