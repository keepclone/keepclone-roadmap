# Plan — U015: a sync that keeps failing gets louder and says what is at risk

Read at main `6f0ea8a6`. `RFC013` option a is the answer this plan
builds; its full text is in the RFC's `00-meta.yml`
(`roady rfc path RFC013`), and the words below are copied from it.
Line numbers are left out on purpose: search for the symbol.

## Open to veto

Prepared under a lead; the maintainer has not read these. Each is a
default taken where the answer left a detail open; strike any.

```yaml
V1 (amended by the lead after review round 1) the instant moves only
   on a pass that reached the server: a record pass, or an exit flush
   whose pull drained or that sent what was owed and the server took
   it, ends Completed while the transfer's last ending is Completed
   with nothing refused. A flush that skipped its pull and sent
   nothing leaves the record pass's ending as it was and stamps
   nothing; a transfer's end never stamps (one with nothing to send
   asks the server nothing).
   Rejected: "the outbox is empty" (an edit typed during every pass
   would stop the clock moving); the record pass alone (a picture
   refused on every pass would never climb, against the answer); any
   Completed flush (a flush that asked nothing reset the ladder at
   every trip to the background, review round 1 finding 1).
V2 before the first window (under 24 hours) a failing phone keeps
   today's "The last sync failed. Trying again shortly."; the three
   at-risk headlines start with the amber. Rejected: the at-risk
   headline from the first failure ("since 5 seconds ago", with
   "report it" over a refusal the next pass clears).
V3 "Not synced since …" (offline, past a day) names the last successful
   sync, so the date and the colour agree. Rejected: the last drained
   pull, which can be later than the instant the colour counts from.
V4 "Last tried" rides on the Schedule, not the Status. The sync screen
   already re-reads the Schedule once a second; on the Status it would
   republish the status every five seconds while sync fails, which
   ADR-0032 r8 exists to prevent. Rejected: a Status field.
V5 a fault on this phone other than SQLite's full-disk error reads as
   a damaged database (report it). Rejected: telling read-only, I/O
   failure or a busy file apart; the answer names the full disk only.
V6 the full-phone remedy ranks after UpdateTheApp and FreeSpace (the
   account is full) and before Report; the systemic remedy never
   answers it. Rejected: first rank (an app too old to write would be
   hidden behind it).
V7 a phone that has never had a successful sync says the at-risk
   sentences with "yet" in place of "since …", as "This device has not
   synced yet" already does: "Changes made here have not reached the
   server yet. If this goes on, report it to whoever runs your
   server." (and the same for the other two).
```

No signal: every ADR-0032 edit below is one the answer names (§1's new
remedy, §2's staleness sentence, the "What the user sees" rows). The
windows, r3 and the Unreachable path do not move.

## Analysis

```text
SD  today: the server answers the pull and refuses the push
shell        core application           engine (pass.rs)           server
  |-- pass -->|------------------------->| 4 pull drains ---------->| 200
  |           |                          |   last_pull_at = now     |
  |           |                          | 10 push ---------------->| 500
  |           |<-- Ok(ServerUnavailable) -|                          |
  |           | last_ending = failed (memory)
  |<-- health Blocked; is_stale false (the pull is 5 s old) -> Calm, for good
```

```yaml
the ladder's clock:
  status.rs Application::status_over: since = last_pull_at, else
    watching_since; is_stale past STALE_AFTER_MILLIS, is_stuck past
    STUCK_AFTER_MILLIS. next_status_change_at reads the same `since`.
  status.rs loudness_of: Blocked is Calm unless stale or stuck
the endings (in memory), sync.rs SyncState:
  last_ending (record pass or flush), last_transfer_ending; written in
  SyncState::record_refusal, record_transfer_refusal, record_transfer,
  sync.rs Application::record_pass (the exit flush) and
  record.rs Application::record_ended (a direct assignment)
  Ending::Refused { is_offline } keeps no cause; sync.rs `refused`
  sorts errors into "the server answered" and "this device"
the full disk is lost on the way up:
  keepclone-sync's SyncError::Storage(keepclone_storage::StorageError::
  Sqlite(SqliteFailure { code: DiskFull })) becomes keepclone-core's
  StorageError::Database(String) in storage.rs `From`; the code is gone.
  note_index.rs `is_refused` reads the same code; its tests and
  changed_records.rs fill a file with PRAGMA max_page_count.
the remedy: status.rs remedy_of; a blocked status gets SyncNow
the pass start: SyncState::last_pass_at, last_transfer_at, stamped at
  dispatch, cleared on Foreground (sync.rs shell_lifecycle)
the shell:
  mobile/lib/sync/sync_words.dart: _blockedSentence, _brokenSentence,
    _staleSentence, lastSyncedFor, outboundImpact, inboundImpact
  mobile/lib/sync/sync_screen.dart: _Summary (the lines below the
    headline), _NextPass (re-reads the Schedule each second)
  mobile/lib/core/core_times.dart: the one file that turns core millis
    into DateTime, with its list of which field carries which unit
```

The old client and Google Keep are in RFC013's body; neither changes the
build.

## Implementation Strategy

### The core

```yaml
Status (messages.rs), new:
  last_successful_sync_at: Option<i64>   # millis; the one name for the
                                         # instant, in the core, the
                                         # device meta key, Dart, words
  at_risk: Option<AtRisk>                # which at-risk headline applies
  last_pull_failed: bool                 # the last record pass ended
                                         # before its pull drained
AtRisk: Outbound | Inbound | ThisDevice
Remedy, new value: FreeDeviceStorage     # this phone out of storage
Schedule, new:
  last_tried_at: Option<i64>             # start of the last record pass,
                                         # exit flush or transfer
```

`at_risk` is not named after `is_stuck`, which already means "past a
week".

1. **The instant.** Device meta key `last_successful_sync_at`, beside
   `watching_since`, written by one Application method called after
   every place an ending is recorded (V1). `status_over` and
   `next_status_change_at` count from it, else from `watching_since`.
   `last_synced_at` stays the last drained pull.
2. **The cause on an ending.** A failed ending says whether the server
   answered, this device failed, or this device's storage is full.
   keepclone-core's `StorageError` gains a variant for SQLite's
   `DiskFull`, set in its `From`; `refused` reads it.
3. **`at_risk`.** Set only when stale, not offline, the last attempt
   failed, and the remedy is not `FreeDeviceStorage`: `Outbound` if
   `has_undelivered_work`; else `ThisDevice` if the failing slot's
   cause is this device; else `Inbound`.
4. **`FreeDeviceStorage`** whenever either slot's last ending is the
   full disk, from that pass on, ranked as V6. Health stays Blocked, so
   the colour follows the ladder.
5. **`last_pull_failed`** set at the end of a record pass from whether
   its pull drained; a flush does not pull and leaves it as it was.
6. **`last_tried_at`** stamped where a record pass, a flush or a
   transfer starts; never cleared by Foreground.

### The shell

`sync_words.dart`, in order for a blocked status: `FreeDeviceStorage` →
"This phone is out of storage. Free some space on it."; `at_risk` → its
sentence with "since <last successful sync>" (V7 when there is none);
stale → "Not synced since <last successful sync>. Check the connection
and sync again." (V3); offline → today's; else "The last sync failed.
Trying again shortly." A broken status that only tries again reads the
same way. The sentences:

```yaml
Outbound:   "Changes made here have not reached the server since 1 day
            ago. If this goes on, report it to whoever runs your server."
Inbound:    "Nothing has come in from the server since 1 day ago. If
            this goes on, report it to whoever runs your server."
ThisDevice: "Sync has not finished on this phone since 1 day ago. If
            this goes on, report it to whoever runs your server."
```

`_Summary`: healthy shows `lastSyncedFor` alone; any other health shows
"Last successful sync …" and "Last tried …" (from the Schedule, read as
`_NextPass` reads it; hidden while absent). `outboundImpact` says
nothing when nothing is owed. `inboundImpact` shows only when
`lastPullFailed` and `atRisk` is not `Inbound`.

## Files to Modify

```yaml
core/crates/keepclone-core/src/application/messages.rs: the fields,
  AtRisk, Remedy::FreeDeviceStorage, last_tried_at on Schedule
core/crates/keepclone-core/src/application/status.rs: the clock,
  at_risk, the remedy rung, last_pull_failed
core/crates/keepclone-core/src/application/sync.rs: the ending's cause,
  last_tried_at, the stamp after each ending, the flush
core/crates/keepclone-core/src/application/record.rs: record_ended
  goes through the same stamp; last_pull_failed
core/crates/keepclone-core/src/application/transfer.rs: the same stamp
core/crates/keepclone-core/src/storage.rs: the full-disk variant
core/crates/keepclone-core/tests/application_sync.rs: the host tests
core/bindings/flutter, mobile/packages/keepclone_core: regenerated
mobile/lib/core/core_times.dart: lastSuccessfulSyncTime, lastTriedTime
mobile/lib/sync/sync_words.dart, sync_screen.dart: the words and lines
mobile/test/sync/: status_fixture.dart, sync_words_test.dart,
  sync_screen_test.dart
doc/adr/0032-what-the-app-says-about-sync.md: a dated revision
core/doc/architecture/application-api.md: the facts, the Schedule, the
  trap below
mobile/doc/architecture/sync.md: the sentences and the lines
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Core: the cause on an ending and the full-disk variant; the instant
   and its stamp; `at_risk`, `FreeDeviceStorage`, `last_pull_failed`,
   `last_tried_at`. Host tests, each proving one claim:
   - pushes answered 500, 429 and a status this build does not read,
     pulls working: Calm, then Warn after a day, Alarm after a week,
     `at_risk` Outbound; a push that then works brings Calm and moves
     the instant.
   - a picture refused on every pass, record passes completing: the
     same ladder, Outbound.
   - nothing owed, the pull answered 500: Inbound past a day, and
     `last_pull_failed`.
   - nothing owed, a fault on this device after a push that worked:
     ThisDevice past a day (through the real boundary where a seam
     exists; otherwise the derivation over a recorded ending).
   - a full disk in a pass: `FreeDeviceStorage` from that pass, Calm
     before a day; another fault on this device never gives it.
   - unreachable: `at_risk` absent, the ladder as today.
   - the instant survives reopening the account; `last_tried_at`
     survives Foreground.
   - an exit flush moves the instant as a pass does.
3. Regenerate the Flutter bindings; add the two getters to
   `core_times.dart` and to its list of units.
4. Shell words and lines; tests proving each sentence above, V3 and V7,
   the healthy screen without "Nothing is waiting to go out", the
   failing screen's two lines, and the inbound line's rule.
5. Docs. ADR-0032: a revision dated the day it lands, added to
   `revised:`; it says why the ladder counts from the last successful
   sync (a drained pull says nothing about the push after it), the new
   remedy in §1, §2's staleness sentence, and the blocked row.
   `application-api.md`: the new facts and why the instant is on disk,
   `last_tried_at` on the Schedule, and a trap on `status.rs`, "The
   pull runs before the push, so the pull's time cannot measure an
   outbound failure" (`doc/architecture/traps/schema.yml`).
   `mobile/doc/architecture/sync.md`: the sentences.
6. Add `ADR-0032` to RFC013's `becomes_artifact`.

## Boundaries

```yaml
- the windows stay 24 hours and 7 days, and r3 stands
- the Unreachable path keeps its words and never says "report it"
- last_synced_at keeps meaning the last drained pull; it answers
  ADR-0032 §6's inbound question and the healthy "Last synced"
- no wire, server or schema change; the instant is a device meta row,
  not a column
- the shell derives no headline: it switches on remedy, at_risk, health
  and the existing flags, and compares no two instants
- a picture too large (413), an owed picture, a full account and a
  stalled download stay off health, as ADR-0032's revisions decided
- no new Failure variant: a command refused by a full phone keeps its
  current answer; only the sync status names it
- no log, no report button, no Settings entry: F154 owns those
- frontend/ is not touched
- the status kept on screen after a failed status read
  (sync_presence.dart) is not this task's
```

## Definition of done

```yaml
product checks (doc/toolbox.md):
  - cd core && cargo fmt --check
  - cd core && cargo clippy --all-targets -- -D warnings
  - cd core && cargo test
  - cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
  - cd core && cargo build -p keepclone-flutter
  - cd mobile && fvm dart format .
  - cd mobile && fvm flutter analyze
  - cd mobile && fvm flutter test
  - cairn arch check
assumptions about the tree:
  - is_stale and is_stuck are computed in status.rs alone
  - the endings are written only in the five places named in Analysis
  - nothing on disk records when a sync last completed; last_pull_at
    and watching_since are the only instants the ladder can read
  - has_undelivered_work is true while a picture refused with an
    unread status is still owed
  - the shell derives no loudness; every surface reads Status.loudness
  - no Dart code outside mobile/lib/sync and its tests switches on
    Remedy exhaustively
```

## Risks

```yaml
- the instant must move on the right evidence, or the icon stays red
  after sync works; the recovery test is what shows it
- right after a restart both slots are empty, so the first completed
  record pass alone must not stamp (V1 needs both slots); a phone
  restarted daily with a refused picture would otherwise never climb
- a server refusing for a day, then accepting, turns amber for a
  moment; that is the promise working
- until F154 lands, "report it" sends the person to someone with no
  details to go on (the RFC accepted this)
- F154 also edits application/sync.rs and record.rs and regenerates the
  bindings; the two are not executed at the same time
```
