# Give the systemic hold banner its own remedy, not the account's

# Abstract

Beside a full account, the banner blames storage for a held settings record

# Context

Found in F077's review (2026-09-14), listed in its result, and filed at
the maintainer's request (2026-09-15).

`SystemicHoldBanner` shows when a record the whole account depends on
(settings, devices, or a kind this build does not know) is set aside. Its
text is a fixed opening followed by the status-wide sentence
(`frontend/lib/sync/presentation/systemic_hold_banner.dart`):

```text
'Something this account itself depends on is held, not just a note. '
+ sentenceFor(status)
```

`sentenceFor` names the single remedy `SyncStatus._remedyOf` picks for
the whole status, worst first. F077 put a full account above "report"
(`frontend/lib/sync/domain/sync_status.dart`), because freeing space moves
everything that waits and a report moves one record. So when a systemic
hold and a full account stand at the same time, the banner reads:

> Something this account itself depends on is held, not just a note.
> Your account is out of storage.

```yaml
implies_a_cause: >-
  it reads as if the record is held because the account is full. The two
  are unrelated: a record refused as account_full stays queued and is not
  held at all (ADR-0028 §3)
hides_the_real_remedy: >-
  without the full account the same banner says "Some records could not be
  read or were refused." Freeing space does not help the held record, and
  that is all the banner says
changes_under_the_user: >-
  once space is freed, the sentence switches to the report one, so the hold
  looks like a new problem
```

Rare: it needs a set-aside settings or devices record and a full account at
once. Nothing is lost and sync behaves correctly. "See what is held" opens
the sync screen, which says both things. ADR-0032's 2026-09-14 revision
says a full account alone raises no banner; that stays true.

# Goal

Make the banner say what the held record needs, whatever else is true of
the account.

# Acceptance Criteria

- With a systemic hold and a full account at once, the banner's text names
  the held record's own remedy and does not mention storage.
- With a systemic hold alone, the banner reads as it does today.
- A full account alone still raises no banner.
- The sync icon and the sync screen still name "free space" first while
  the account is full.
- `fvm flutter analyze` is clean and `fvm flutter test` passes.

# Open Questions

- Where the banner's remedy comes from: `_remedyOf` asked over the systemic
  rows only, or a sentence the banner owns for each hold reason.
- Whether the banner needs a second sentence at all, since "See what is
  held" already leads to the full story.

# Evidence

- `frontend/lib/sync/presentation/systemic_hold_banner.dart` - the fixed
  opening plus `sentenceFor(status)`
- `frontend/lib/sync/presentation/sync_status_text.dart` -
  `_brokenSentence`, one sentence per remedy
- `frontend/lib/sync/domain/sync_status.dart` - `_remedyOf`, full account
  before report
- `frontend/test/sync/systemic_hold_banner_test.dart`
- `doc/adr/0032-what-the-app-says-about-sync.md` - the 2026-09-14 revision,
  "Loud, and not systemic"
- F077's `50-result.md` - the follow-up this came from
