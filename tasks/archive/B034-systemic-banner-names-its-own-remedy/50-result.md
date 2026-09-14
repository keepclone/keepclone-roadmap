# Result — B034

## Commit

```text
fix(sync): let the systemic banner say what the held record needs

The banner followed its opening with the status-wide sentence, so beside
a full account it said "Your account is out of storage.", beside a held
note it could name the note's remedy, and on a stale device "Not synced
since". Each read as the reason the record was held, none released it,
and the sentence changed once the other fact cleared.

The status now carries the systemic rows' own remedy, derived next to
severity from the same rows, and the banner reads only that. The icon and
the sync screen still name the status's remedy.

Closes B034
```

## Summary

`SystemicHoldBanner` used to append `sentenceFor(status, now)`, which is
the whole status's sentence: `remedy` ranks every outstanding fact (a full
account above "report", a note's "update the app" above a settings
record's "sync now"), and its "sync now" branch reads `isStale`. The
banner now names what the systemic rows themselves need.

```yaml
domain: >-
  SyncStatus.systemicRemedy — _remedyOf asked over the systemic held rows
  (from needingAttention) and systemic quarantined versions, with
  updateRequired and accountFull false; none while severity is local.
  The systemic rows are picked out once (_systemicRows) and severity is
  derived from the same result, so the null-kind rule has one copy.
text: >-
  systemicHoldSentenceFor(status) — the opening plus the per-remedy
  sentence for systemicRemedy, reading nothing else of the status. The
  per-remedy strings moved into _remedySentence, which _brokenSentence
  also uses behind its unchanged isStale branch.
banner: renders systemicHoldSentenceFor(status); no clock read
unchanged: >-
  status.remedy and its ranking, sentenceFor for every status, when the
  banner shows, severity, loudness, the detail types
```

Where to look first: `_systemicRows` and the `systemicRemedy` argument in
`SyncStatus.from`, then `_brokenSentence` against its old form — it has to
be byte-identical for the icon and the screen.

## Changes

```yaml
frontend/lib/sync/domain/sync_status.dart: >-
  systemicRemedy field and doc; _systemicRows replaces _severityOf, whose
  loop is now an isNotEmpty over its result; SyncRemedy's "exactly one"
  doc says a status carries two, asked of different rows; _remedyOf's doc
  says it is asked twice and why the systemic one is guarded; unknown, ==,
  hashCode
frontend/lib/sync/presentation/sync_status_text.dart: >-
  systemicHoldSentenceFor; _remedySentence shared with _brokenSentence;
  _setAsideSentence folded into _brokenSentence
frontend/lib/sync/presentation/systemic_hold_banner.dart: >-
  renders the new sentence; its doc says which remedy it names and why
frontend/test/sync/sync_status_test.dart: >-
  statusOf takes an optional severityOf (default the shipped table);
  group "the systemic remedy" (11 tests), group "the systemic hold
  sentence" (4 tests)
frontend/test/sync/systemic_hold_banner_test.dart: >-
  quarantineAVersion takes optional seq, recordId and errorType whose
  defaults reproduce the old row; two widget tests
frontend/doc/architecture/sync-status.md: >-
  derivation list; a paragraph on the systemic remedy after "Every broken
  state names exactly one remedy"; the full-account and banner bullets;
  trap "A sentence about the systemic rows must not read the whole status"
```

## Tests

```yaml
baseline: analyze clean; 2578 tests, all passed
gate:
  format: "368 files, 0 changed, on both runs"
  analyze: "No issues found!"
  test: "+2595: All tests passed! (baseline 2578, plus 17 new)"
greps:
  sentenceFor_in_banner: nothing
  systemicRemedy_in_text: "2 hits (doc line 34, code line 42)"
  RecordKind_in_banner_and_text: nothing
  must_not_touch_paths: nothing
  cairn_context_banner: lists the new trap under traps
  cairn_arch_check: no findings
the_tests_can_fail:
  status_wide_inputs_to_systemicRemedy: 7 of the new domain/text tests fail
  no_guard_while_severity_local: 3 fail (local only, frozen row, none iff local)
  banner_back_on_sentenceFor: both new widget tests fail
unedited_and_passing: >-
  the existing "each remedy has its own sentence", stale and never-synced
  sentence tests, and the six existing banner widget tests
by_hand: none — no device or running stack is in this plan's gate
```

Acceptance criteria, by test:

| criterion | covered by |
|---|---|
| systemic hold + full account: own remedy, no storage | domain "a settings record to report, beside a full account…"; text "beside a full account it says nothing about storage…"; widget "beside a full account…" |
| systemic remedy differs from a held note's | domain: refused note, note from a newer build, note needing a newer writer; text "beside a note from a newer build"; widget "beside a held note…" |
| "no key yet" on a stale status: set aside, not "Not synced since" | text "…on a stale device, is set aside rather than out of date" (last sync 2 days ago, and never synced) |
| systemic hold alone, not stale: text exactly as today | text "a systemic hold alone on a fresh device reads as it always has" (report, update, sync now) |
| full account alone raises no banner; down below the API floor | existing widget tests, unedited |
| icon and screen unchanged; "out of storage" first while full | the text tests check `sentenceFor` beside each case; icon and screen tests unedited and untouched |

## Documentation

- `frontend/doc/architecture/sync-status.md` updated as listed, with the
  trap bound to the banner and `sync_status_text.dart`.
- ADRs left alone. None says the banner names the status-wide remedy.
  ADR-0032's 2026-09-14 revision ("a full account raises no banner") is
  still true, and the plan's rule was to stop if one said otherwise.

## Follow-up

None found.
