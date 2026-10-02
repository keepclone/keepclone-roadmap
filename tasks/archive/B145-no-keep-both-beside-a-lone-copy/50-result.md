# Result

## Commit

On `fix/B145-no-keep-both-beside-a-lone-copy`, tip **2b5d1bd**, three
commits over 63f37ef:

```text
22ef2b7 test(sync): refuse an acknowledgement no notice names, as the core does
293cbf4 fix(sync): give a lone copy one button that names no second note
2b5d1bd doc(sync): say the copy alone has its own button   (Closes B145)
```

## Summary

Where the copy stands alone, its note gone (`NoSuchNote`, which is
every `DeletedElsewhere` review) or in the trash (a horizon case only),
the review's one button now reads *Got it* instead of *Keep both*. It
sends the same `AcknowledgeNotice{copy_id}` through the screen's
existing `_acknowledge`, closes, and says nothing. The explanation
under it is the old `keepBothAloneExplanation` sentence, renamed with
the label. Beside two notes the three outcomes are drawn exactly as
before. The lead's fork: R1 = A, V1 (the trashed original takes the
same button), V2-V5 as the plan's defaults.

## Changes

```yaml
mobile/lib/sync/copy_words.dart:
  acknowledgeCopyAloneLabel = 'Got it' and
  acknowledgeCopyAloneExplanation, which replace keepBothAloneExplanation,
  with the comment on why the label differs there: one note on screen,
  the old client's label, and why not Keep the copy
mobile/lib/sync/copy_review_screen.dart:
  _Review takes onAcknowledge; compared == null draws one filled
  _Outcome wired to it, otherwise the three as before; _body passes
  _acknowledge; the class doc and _acknowledge's doc name the lone copy
mobile/test/sync/copy_notice_test.dart:
  the fake refuses NoSuchNotice for a copy no notice names; the
  copy-alone tests point at the new label and pin "no Keep both"; three
  new tests (DeletedElsewhere press, trashed-original press, purged
  while open); the two-note tests pin Keep both present and Got it absent
mobile/doc/architecture/sync.md:
  the outcome table gains Got it; the read table's two copy-alone rows
  name it; the Keep both sentence and the "Wherever the copy stands
  alone" sentence say the lone copy has its own button and why
```

## Tests

```text
cd mobile && fvm dart format .     0 changed
cd mobile && fvm flutter analyze   No issues found!
cd mobile && fvm flutter test      +1527 All tests passed (baseline 1524)
both greps                         nothing
git diff --stat 63f37ef -- core frontend mobile/lib/core mobile/packages
                                   empty
```

- Red at the base screen: 9 tests, each on a missing *Got it* or a
  present *Keep both* (40-log.md has the lines).
- Mutation: *Keep both* back on the lone case fails the same 9.
- Frames: `{keepclone}/screenshots/B145-69df2bd`, 16
  PNGs: the note-gone (DeletedElsewhere) and note-trashed (horizon)
  screens, light and dark, text scale 1.0 and 2.0, each at the top and
  scrolled to the end. Rendered with Roboto from the pinned SDK, so the
  text is real text.

## Deviations

- The two constants went into `copy_words.dart` before the red run
  (the plan has the tests first, then the words), under a temporary
  alias, uncommitted, so the tests failed on assertions and not on a
  compile error. The honest fake needed no seeding: every test that
  acknowledges already seeded its notice.
- The doc went into its own commit, which carries `Closes B145`.

## Documentation

`mobile/doc/architecture/sync.md` as above. No ADR edit (ADR-0027 names
no button). `_finish`, the refusal arms, `copyReviewLead` and
`copyReviewTitle`, `_keepBoth` and its snackbar guard, `_deleteTheCopy`,
`_keepTheCopy`, `_NoticeAlone`, the banner, `sync_presence.dart`,
`lib/core`, `core/`, `frontend/` and `test/support/fake_core_client.dart`
are untouched.

## Findings

- `_keepBoth`'s "Both notes kept only where two notes were on screen"
  guard is now reachable only in a race (the note leaves between the
  draw and the press, with no redraw in between); kept, as the plan
  says. Its doc comment still speaks of "a copy standing alone", which
  is still the case it guards, so it was left as a boundary.
- `copyOfTrashedNoteExplanation` ends "or keep the copy as a note of its
  own", which the explanation under *Got it* repeats in other words; it
  reads fine on the frames, but the maintainer may want to see the two
  together (`trashed-*-top.png`).

## Follow-up

- **B124's acceptance criterion goes stale**: it says a trashed note
  redraws to "the copy and *Keep both* only"; after this task that is
  "the copy and its one button" (*Got it*). The lead's to change in
  B124.
- B125: if its lead for the alone case names the single way out, it
  names *Got it*.

## Phone step (for the maintainer's batch)

Two signed-in clients on one account. It ran on the dcb097b batch:
*Device check* below.

```yaml
1_deleted_elsewhere: phone offline; open note N, type a word, leave.
  Second client: trash N, delete it forever. Phone online, pass runs.
  Expect: banner "A note you had changed here was deleted on another
  device..."; Review -> the copy alone, the deleted-elsewhere lead and
  copyAloneExplanation, ONE button "Got it", no Keep both.
  Press it: the list, nothing said, the banner gone, the copy in the
  list as an ordinary note. Restart the app: no banner.
2_largest_font: the same screen at the largest font scale, readable.
not_on_a_phone: the trashed-original case needs a device back past the
  horizon; the widget test and the trashed-* frames stand in.
```

## Device check

```yaml
date:    2026-09-27
by:      the lead's agent
build:   a debug build of main at dcb097b, APK sha256
         49ddb8285e58a70e77deacd39daff07c54d334b9d2cbab5806b97138aeb924b1
devices: Galaxy S23 (SwiftKey) and emulator-5554 as the
         second client, on one account on the machine-wide stack
offline: the phone's `adb reverse` removed; the app said "Offline. Your
         changes are saved on this device."
frames:  {keepclone}/screenshots/dcb097b
```

- **1_deleted_elsewhere: PASS.** The phone offline typed "offlineword"
  into N; the emulator trashed N and deleted it forever. Back online,
  the banner: "A note you had changed here was deleted on another
  device, so your changes were kept as a new note." Review: "The kept
  copy", the deleted-elsewhere lead, the copy alone, **one** button
  *Got it*, no *Keep both*. *Got it* led to the list, nothing said, no
  banner, the copy an ordinary card. After a force-stop and a cold
  start, no banner. The copy reached the emulator.
  Frames: `phone-B145-9-banner.png`, `phone-B145-9-review.png`,
  `phone-B145-9-after-got-it.png`, `phone-B145-9-after-restart.png`.
- **2_largest_font: PASS, with a finding.** At `font_scale` 2.0 the
  screen is readable and scrolls to *Got it*. But its last line
  ("…stops coming back.") ends under the navigation bar even fully
  scrolled; `B181` carries it. `font_scale` was set back to 1.0.
  Frames: `phone-B145-10-review-largest-font.png`,
  `phone-B145-10-review-largest-font-scrolled.png`.
