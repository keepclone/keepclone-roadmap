# Log — U018

## Setup

Branch `feat/U018-headline-over-an-unsealed-edit`, cut from main at
d4517683 (checked: `git log --oneline -1 main` printed d4517683).

## Baseline at d4517683

```yaml
fvm dart format .:     0 changed (215 files)
fvm flutter analyze:   No issues found
fvm flutter test:      1592 passing, 0 failing, before the new tests
cairn adr check:       no findings
greps:
  "Changes waiting to be sent" in sync_words.dart:      nothing
  "idle when status.queued > 0" in sync_status_action:  one hit (:84)
  "hasUndeliveredWork" in sync_status_action:            nothing
  badge line "isLabelVisible: (status?.queued ?? 0) > 0": one hit (:48)
  "held for the maintainer" in sync.md:                  one hit (:433)
  "Not in the headline, the badge or the tooltip":       one hit (:465)
  "2026-09-26" in ADR-0032:                              nothing
```

The new tests were written before the change and run at d4517683 (the
full suite and `test/sync/sync_screen_test.dart` alone). Red, each for
the reason the claim names:

```yaml
sync_words_test:
  an edit not sealed yet says changes are waiting:  got "Everything is synced"
  a picture owed says changes are waiting:          got "Everything is synced"
  a device that never synced ...:                   got "Nothing is waiting to sync"
sync_status_action_test:
  an edit not sealed yet shows the arrow:           got cloud_done_outlined
  a picture owed shows the arrow:                   got cloud_done_outlined
  the arrow over work owed stands still ...:        got cloud_done_outlined
  ... said on the tooltip and the semantics value:  got "Everything is synced"
sync_screen_test:
  online, an edit not sealed yet is waiting in the headline ...:
                                                    no "Changes waiting to be sent"
```

Green at the base, by design: `an activity is still named over it`
(sync_words) — a guard that the new arm sits after the activity arms,
which no base code could break. The plan's "each new claim fails" holds
for every claim about the change; this one pins D5's order.

## Decisions

- **The maintainer's (2026-09-26):** option (a) — the headline, the
  tooltip and the glyph read `Status.has_undelivered_work`, no count,
  the glyph follows; the ADR-0032 revision is authorised for this task.
- **The lead's confirmation, open to the maintainer's veto at accept:**
  the plan's D1-D7 — D1 "Changes waiting to be sent"; D2 the glyph on
  the flag alone; D3 the arrow still while idle; D4 the badge on
  `queued`; D5 the flag arm after the counted arms and before both
  settled arms; D6 the ADR-0032 edits as drafted; D7 the trap keeps its
  heading and binds `sync_status_action.dart` too.
- **ADR-0032's `alternatives:`.** The lead's brief listed the Revisions
  entry, the table rows, the "Cost accepted" bullet and `revised:`, and
  said "as the plan drafts it"; the plan's D6 drafts two
  `alternatives:` entries too, and `00-RULES.md` reads an empty
  alternatives list beside prose that argues against something as the
  tell of an unargued decision. Both entries are in, as drafted; they
  are the part most open to veto. No other ADR file changed.

## Deviations

- The table's sentence under it ("Work owed is `has_undelivered_work`
  …") is written as the plan drafts it, as its own paragraph under the
  table.
- sync.md's trap names the healthy idle cells as a yaml block, the
  shape the outbound line's rule above it already has.

## Tip

afece3e4 on `feat/U018-headline-over-an-unsealed-edit` (one commit over
d4517683). At the tip: format 0 changed, analyze clean, 1601 passing
(1592 + 9 new), `cairn adr check` no findings, every Definition-of-done
grep as expected, `git diff --stat d4517683 -- core frontend
mobile/lib/core mobile/packages` empty. The commit hook's ten
`may_depend_on` notices are on core slices this task does not touch.

## Review round 1 (lead, on afece3e4)

- **Base is now 5c8360cf** (main moved: B158, core and core docs only).
  Rebased with no conflict.
- **Test gap closed.** Nothing pinned that the idle arrow over queued
  rows stands still. "the arrow over work owed stands still, and
  uploading pulses" gains a `queued: 2` case. Checked by mutation:
  `working` as `activity != idle || queued > 0` failed it (expected
  opacity 1.0, got 0.675), then reverted. The count stays 1601: the
  case sits inside an existing test.
- **Emulator step 7** added to the result: the arrow that never
  settles (the plan's first Risk).
- **ADR-0032, inside the authorised revision:** the 2026-09-26 entry
  loses its sentence on the earlier client's window (the maintainer's
  2026-09-23 ruling keeps an earlier client out of ADRs); the
  reasoning that the 2026-09-16 entry was about pictures and a count
  stays. "The flag now feeds those" reads "The flag feeds those". §1
  now says the glyph and the sentence say changes are waiting, with no
  count, and the badge counts where rows are queued. Nothing else in
  the record moved.
- **Attribution corrected in the plan:** its analysis said ADR-0032's
  binds were "F117/D013"'s; F117 alone moves them. The log never named
  either for binds.
- Tip **08a435f3** over 5c8360cf, one commit, `Closes U018`. Full
  Definition of done again: format 0 changed, analyze clean, 1601
  passing, `cairn adr check` no findings, greps as expected, `git diff
  --stat 5c8360cf -- core frontend mobile/lib/core mobile/packages`
  empty.

## Review round 2 (08a435f3): accept

- Two wording nits fixed by the lead in agent1 and amended in: ADR-0032 §1
  no longer says the sentence carries no count (it counts queued rows), and
  the "now" in "What it reverses" is gone. Tip 08814195.
