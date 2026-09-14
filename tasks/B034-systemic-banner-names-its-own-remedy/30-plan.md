# Plan — B034

## Analysis

```yaml
banner:
  file: frontend/lib/sync/presentation/systemic_hold_banner.dart
  shows_when: >-
    _escalates — health broken, severity systemic, not updateRequired.
    Right; unchanged by this task
  text: >-
    inline opening + sentenceFor(status, DateTime.now()), the status-wide
    sentence the icon's tooltip and the sync screen's headline also read
domain:
  file: frontend/lib/sync/domain/sync_status.dart
  severity: >-
    _severityOf asks severityOf(kind) per row inside SyncStatus.from; a
    quarantined version with no kind counts as systemic. The per-row answer
    is not kept: nothing outside `from` can tell a systemic row from a local
    one
  remedy: >-
    _remedyOf over needingAttention + quarantined + accountFull +
    updateRequired, worst first: updateTheApp > freeSpace > report > syncNow
text:
  file: frontend/lib/sync/presentation/sync_status_text.dart
  _brokenSentence: >-
    switch on status.remedy; syncNow and none go through _setAsideSentence,
    which returns the stale sentence ("Not synced since …") when
    status.isStale — a second status-wide read
constructor_sites: >-
  SyncStatus(...) is built only in SyncStatus.from and SyncStatus.unknown;
  tests go through `from` (statusOf in sync_status_test.dart)
harness: >-
  frontend/test/support/test_harness.dart can quarantine a version of any
  kind and report a full account (reportAccountStorage), but starts its
  staleness window at construction, so a stale status is not reachable
  there without a clock
```

## Implementation Strategy

Decided with the maintainer (see `10-description.md`, Goal). In short:

```text
SD — what the banner reads, after

SyncStatus.from ──severityOf(kind)──▶ systemic rows ─┬─▶ severity        (as today)
                                                     └─▶ systemicRemedy  (new)
                 all rows + accountFull ─────────────────▶ remedy         (as today)

SystemicHoldBanner ─▶ systemicHoldSentenceFor(status) ─▶ reads systemicRemedy only
SyncStatusIcon, SyncScreen ─▶ sentenceFor(status, now) ─▶ reads remedy, isStale (as today)
```

1. **Domain.** `SyncStatus` gains `systemicRemedy`: the remedy of the
   systemic rows alone, derived in `from` next to severity. It is
   `_remedyOf` asked over the systemic held rows (from `needingAttention`)
   and the systemic quarantined versions, with `updateRequired` passed
   through and `accountFull` as `false`; and it is `SyncRemedy.none`
   whenever severity is local. Severity and the systemic remedy decide
   "which rows are systemic" once, through the same predicate, so the
   null-kind rule has one copy.
2. **Text.** `sync_status_text.dart` gains `systemicHoldSentenceFor`, the
   banner's whole text: the existing opening plus the sentence for
   `systemicRemedy`, read from that remedy and nothing else of the status.
   The per-remedy sentences are pulled into one remedy-only function that
   both it and `_brokenSentence` use; `_brokenSentence` keeps its `isStale`
   branch for syncNow/none in front of it, so the icon and screen are
   byte-identical. For the banner, syncNow and none are "Some records are
   set aside and are not syncing."
3. **Banner.** Renders `systemicHoldSentenceFor(status)`; no longer reads
   `sentenceFor` or the clock.

```yaml
rejected:
  banner_sentence_per_hold_reason: >-
    needs per-row severity, which only the domain has — a kind switch in
    presentation would copy the severity table ADR-0024 §6 gives the
    owning domain
  no_second_sentence: >-
    an alarm with no remedy; "update the app" is the most actionable case
  reuse_brokenSentence_as_is: >-
    its syncNow branch reads status.isStale, so the banner would say "Not
    synced since …" about a held settings record (maintainer, 2026-09-15)
  severity_on_the_detail_types: >-
    OutboxHoldDetail and QuarantineDetail are payload-free by construction
    and copied into bug reports; a field there changes reportTextFor and
    buys nothing the derivation cannot say
  reorder_remedyOf: changes the icon and screen, which must not move
```

## Files to Modify

```yaml
frontend/lib/sync/domain/sync_status.dart: >-
  the systemicRemedy field, its doc (what it ignores and why), its
  derivation in `from`, `unknown`, ==, hashCode; the doc of SyncRemedy /
  _remedyOf where they say "exactly one" remedy per status, so they do not
  contradict a second one
frontend/lib/sync/presentation/sync_status_text.dart: >-
  systemicHoldSentenceFor; the remedy-only sentence shared with
  _brokenSentence
frontend/lib/sync/presentation/systemic_hold_banner.dart: >-
  renders systemicHoldSentenceFor; its doc says which remedy it names
frontend/test/sync/sync_status_test.dart: >-
  the systemic remedy table, the banner sentence cases, the icon sentence
  unchanged beside a systemic hold
frontend/test/sync/systemic_hold_banner_test.dart: >-
  the widget cases through the real harness
frontend/doc/architecture/sync-status.md: >-
  the derivation list, the "Every broken state names exactly one remedy"
  paragraph, the SystemicHoldBanner bullet, and a trap (below)
```

## Task Checklist

1. Baseline: `fvm flutter analyze` and `fvm flutter test` on the untouched
   tree; record any failure that exists before the first edit.
2. Domain: add and derive `systemicRemedy` (strategy §1).
3. Domain tests, `sync_status_test.dart`, a group for the systemic remedy.
   Claims to prove, each through `statusOf`:
   - a systemic "report" hold beside a full account: systemic remedy is
     report, status remedy stays freeSpace
   - a systemic "no key yet" hold beside a refused note: syncNow vs report
   - a systemic "no key yet" hold beside a note from a newer build:
     syncNow vs updateTheApp
   - a systemic "report" hold beside a note that needs a newer writer:
     report vs updateTheApp
   - a systemic hold alone: both remedies agree
   - only local holds, and a full account alone: systemic remedy is none
   - two systemic records needing different remedies: the worse one
     (updateTheApp over report), same ladder as `remedy`
   - a quarantined version with no kind counts as systemic, and its error
     type decides the remedy
   - systemic remedy is none exactly when severity is local, across the
     table
   - a held row its owning domain is holding (frozenByOwningDomain) on a
     systemic kind moves no systemic remedy
   - two statuses that differ only in systemic remedy are not equal
4. Text: `systemicHoldSentenceFor` and the shared remedy-only sentence
   (strategy §2).
5. Text tests, `sync_status_test.dart`. Claims:
   - a systemic "no key yet" hold on a stale status says "Some records are
     set aside and are not syncing." and never "Not synced since" — the
     maintainer's case; reachable here through `watchingSince` /
     `lastSuccessfulSync`, not in the widget harness
   - a systemic hold beside a full account: the banner sentence has no
     "storage", and `sentenceFor` for the same status is still "Your
     account is out of storage."
   - the banner sentence for a systemic hold alone on a fresh status is
     exactly today's string (opening + the remedy's sentence)
   - the existing "each remedy has its own sentence" and stale-sentence
     tests pass unedited
6. Banner: render the new sentence (strategy §3).
7. Widget tests, `systemic_hold_banner_test.dart`, through the harness.
   Claims:
   - a systemic hold and a full account: the banner is up and names the
     systemic record's remedy, and no text in it mentions storage
   - a systemic hold beside a quarantined note with a different remedy:
     the banner names the systemic one
   - the existing cases (raised, not for a note, not for a full account
     alone, nothing outstanding, the action, down under the update banner)
     pass unedited
8. Docs, `frontend/doc/architecture/sync-status.md`: the systemic remedy in
   the derivation paragraph; that the banner names the systemic rows'
   remedy while the icon and screen name the status's, and why; and a
   trap:
   - heading stating the claim, e.g. "A sentence about the systemic rows
     must not read the whole status"
   - `binds:` `frontend/lib/sync/presentation/systemic_hold_banner.dart`
     and `frontend/lib/sync/presentation/sync_status_text.dart`
   - prose: `remedy` and `isStale` are whole-status facts, and the
     per-remedy sentence the icon uses branches on staleness
9. `fvm dart format .`, then the done gate.

## Boundaries

```yaml
must_not_change:
  - what: status.remedy and _remedyOf's ranking
    why: the icon and the sync screen name free space first while the
      account is full (ADR-0032 2026-09-14); only a second, narrower
      derivation is added
  - what: sentenceFor's output for any status, _brokenSentence's isStale
      branch included
    why: the icon's tooltip, its semantics value and the screen's headline
      read it; a stale device must still say "Not synced since"
  - what: when the banner shows (_escalates), severity, loudness
    why: ADR-0032's 2026-09-14 revision — a full account alone raises no
      banner — and ADR-0024 §6's ladder are not this task's
  - what: OutboxHoldDetail, QuarantineDetail
    why: payload-free by construction and copied into bug reports
      (ADR-0024 §9); severity does not go onto them
must_not_add:
  - what: any RecordKind switch or kind→severity mapping in presentation
    why: severity is declared by the owning domain (ADR-0024 §6,
      ADR-0026 "Escalation, not lockdown"); the banner reads the derived
      remedy
must_not_touch:
  - frontend/lib/sync/presentation/sync_status_icon.dart
  - frontend/lib/sync/presentation/sync_screen.dart
  - frontend/lib/sync/domain/record_attention.dart
  - frontend/lib/sync/presentation/record_attention_text.dart
  - frontend/lib/sync/domain/sync_status_tracker.dart   # the field is
    # derived inside `from`; the tracker passes the same facts
  - frontend/test/sync/sync_status_icon_test.dart
  - frontend/test/sync/sync_screen_test.dart
  - doc/adr/                 # no recorded decision changes; if one is
    # found stating the banner shows the status-wide remedy, stop and ask
  - backend/
```

## Definition of done

```sh
cd frontend && fvm dart format .       # second run: 0 changed
cd frontend && fvm flutter analyze     # No issues found
cd frontend && fvm flutter test        # all green

# the banner no longer reads the status-wide sentence
grep -nw "sentenceFor" frontend/lib/sync/presentation/systemic_hold_banner.dart
#   returns nothing

# the banner text reads the new remedy, and nothing in presentation
# decides severity from a kind
grep -n "systemicRemedy" frontend/lib/sync/presentation/sync_status_text.dart
#   at least one hit
grep -n "RecordKind" frontend/lib/sync/presentation/systemic_hold_banner.dart \
  frontend/lib/sync/presentation/sync_status_text.dart
#   returns nothing

# the surfaces that must not move were not edited
git status --porcelain -- \
  frontend/lib/sync/presentation/sync_status_icon.dart \
  frontend/lib/sync/presentation/sync_screen.dart \
  frontend/lib/sync/domain/sync_status_tracker.dart \
  frontend/lib/sync/domain/record_attention.dart \
  frontend/lib/sync/presentation/record_attention_text.dart \
  frontend/test/sync/sync_status_icon_test.dart \
  frontend/test/sync/sync_screen_test.dart \
  doc/adr backend
#   returns nothing

# the trap is registered against the banner
cairn context frontend/lib/sync/presentation/systemic_hold_banner.dart
#   lists the new trap under `traps`
```

## Risks

```yaml
severity_and_systemic_remedy_disagree:
  what: >-
    two copies of "which rows are systemic" drift — e.g. the null-kind rule
    in one and not the other — and a banner shows with remedy none
  shows_as: the "none exactly when severity is local" claim in step 3
syncNow_fallback_leaks_into_local:
  what: >-
    _remedyOf returns syncNow for an empty input, so a local-only status
    would carry systemicRemedy syncNow
  shows_as: the "only local holds: none" claim in step 3
icon_text_moves_in_the_refactor:
  what: >-
    pulling the per-remedy sentences out of _brokenSentence drops or
    reorders the isStale branch for the icon
  shows_as: >-
    the existing stale and per-remedy sentence tests in sync_status_test,
    run unedited, and the untouched icon and screen tests
frozen_by_owning_domain_counted:
  what: >-
    the systemic filter reads `held` instead of `needingAttention`, so
    typing in an open settings editor (if one ever holds) names a remedy
  shows_as: the frozenByOwningDomain claim in step 3
```
