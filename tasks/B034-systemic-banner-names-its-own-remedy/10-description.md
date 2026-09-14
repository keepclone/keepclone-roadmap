# Give the systemic hold banner its own remedy, not the account's

# Abstract

The systemic banner names a remedy chosen over the whole status, so a full
account, a held note or staleness can speak for a held settings record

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

`sentenceFor` names the single remedy `SyncStatus._remedyOf` picks over
**every** outstanding fact, worst first: the systemic rows, the local ones
beside them, and the account's own state. F077 put a full account above
"report", so beside a full account the banner reads:

> Something this account itself depends on is held, not just a note.
> Your account is out of storage.

```yaml
implies_a_cause: >-
  it reads as if the record is held because the account is full. The two
  are unrelated: a record refused as account_full stays queued and is not
  held at all (ADR-0028 §3)
hides_the_real_remedy: >-
  without the full account the same banner says "Some records could not be
  read or were refused." Freeing space does not help the held record
changes_under_the_user: >-
  once space is freed, the sentence switches, so the hold looks like a new
  problem
```

**The full account is one instance of a wider leak**, which preparation
found and the maintainer brought into scope (2026-09-15):

| the systemic record needs | also true | banner's second sentence today |
|---|---|---|
| report | account full | "Your account is out of storage." |
| sync now (no key yet) | a note refused | "Some records could not be read or were refused." |
| sync now (no key yet) | a note from a newer build | "This app is too old to sync some records. Update it." |
| report | a note needs a newer writer | "…Update it." |
| sync now (no key yet) | nothing synced for a day | "Not synced since …. Check the connection and sync again." |

The last row leaks through a different door: the "sync now" sentence
branches on `status.isStale`, which is a fact about the whole status.

Rare: each needs a set-aside settings or devices record beside something
else wrong. Nothing is lost and sync behaves correctly. "See what is held"
opens the sync screen, which says both things. ADR-0032's 2026-09-14
revision says a full account alone raises no banner; that stays true.

# Goal

Make the banner say what the systemic records themselves need, whatever
else is true of the account.

Decided with the maintainer (2026-09-15):

```yaml
scope: >-
  any remedy that is not the systemic records' own — a full account, a held
  note's, and staleness
source: >-
  a remedy derived in the domain over the systemic rows only, next to
  severity, because which rows are systemic is the owning domain's answer
  (ADR-0024 §6) and is known only where severityOf is asked. Not a
  sentence per hold reason in the banner, and not dropping the sentence
wording: >-
  the per-remedy sentence the icon already uses, but the remedy's own
  sentence with no status-wide branch — "sync now" is "Some records are set
  aside and are not syncing." whether or not the status is stale
```

# Acceptance Criteria

- With a systemic hold and a full account at once, the banner names the
  systemic record's own remedy and does not mention storage.
- With a systemic hold whose remedy differs from a held note's beside it,
  the banner names the systemic record's remedy, not the note's.
- With a systemic "no key yet" hold on a stale status, the banner says
  "Some records are set aside and are not syncing." and not "Not synced
  since".
- With a systemic hold alone on a status that is not stale, the banner's
  text is exactly what it is today.
- A full account alone still raises no banner, and the banner still stays
  down while the build is below the API floor.
- The sync icon and the sync screen say what they say today for every
  status; in particular "Your account is out of storage." first while the
  account is full.
- `fvm flutter analyze` is clean and `fvm flutter test` passes.

# Evidence

- `frontend/lib/sync/presentation/systemic_hold_banner.dart` - the fixed
  opening plus `sentenceFor(status)`
- `frontend/lib/sync/presentation/sync_status_text.dart` -
  `_brokenSentence`, one sentence per remedy; `_setAsideSentence`, the
  `isStale` branch
- `frontend/lib/sync/domain/sync_status.dart` - `_remedyOf` over all rows,
  full account before report; `_severityOf`, the only place row severity
  is asked
- `frontend/test/sync/systemic_hold_banner_test.dart`
- `doc/adr/0032-what-the-app-says-about-sync.md` - the 2026-09-14 revision,
  "Loud, and not systemic"
- `doc/adr/0024-unapplicable-records-are-quarantined.md` §6 - severity is
  per kind and owned by the domain
- F077's `50-result.md` - the follow-up this came from
