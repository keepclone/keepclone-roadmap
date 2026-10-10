# Result — F154: a log on the phone, read and shared from Settings

Branch `feat/F154-app-log-in-settings`, one commit `fc9352ec` on main
`a97739c6`, committed in the slot under the lead's brief. The brief took
over: the status commands (`roady task start` / `review` not run), the
store commit (nothing committed in the store), and the commit itself
(done here with the permission the lead passed on). The emulator step
is not run; see "Device check".

## Commit

```text
feat(settings): keep a log on the phone a person can read and share

A sync that failed for days left nothing on the phone to report: the
shell logged to logcat only, which a person cannot read, and the core
logged nothing.

The core now says how each pass ended as CoreEvent::Logged, once when
an ending starts and once when it changes, with the status code or
error kind and how many passes the run lasted; a 503 every five
seconds is two lines, not one per pass. The shell writes those lines
and its own records to a file of JSON lines capped at 5 MB and 30
days, at a level the person picks. Settings gains a Help section whose
App log row opens the log newest first, with Share, through Android's
share sheet as a text file, and Clear, which asks first. No line
carries note content, a label or device name, the server's address or
a secret; a core test holds that over marked content.

api.rs's start doc now says a start over a dead thread reads the
database path too.

Closes F154
```

## Summary

```yaml
core:
  event: CoreEvent::Logged { level: LogLevel, line } — LogLevel is
    Debug, Info, Warning, Error
  rule: application/pass_log.rs. Each pass (notes: record pass and
    exit flush; pictures: transfer) keeps a run — the ending last said
    and how many passes ended that way. An equal ending is counted and
    silent; a different one is said with the run it ends:
    "Notes sync: completed (after 12 passes that ended: the server is
    not answering right now (HTTP 503))". The first ending since the
    account opened is always said. Cancel says nothing.
  where: every ending already goes through SyncState (record_finished,
    record_refusal, record_transfer_refusal, record_transfer); each
    hands the ending to its run, so the log reads exactly what the
    status reads. The line is the first event of the step or flush that
    ended the pass.
  levels: completed and unreachable info; 429/5xx, upgrade, signed
    out, account full, unread status, refused picture warning; storage
    (device full apart), local record, keyring error
shell:
  lib/core/core_log_lines.dart: Logged -> Logger('core'), listened to
    in main() before the first Command.start
  lib/app_logging.dart: one root listener, two places — logcat as
    before, and the file at the person's level; root level is the
    lower of the two and follows the choice
  lib/log/ (new slice): the file (JSON lines, ordered writes, 5 MB /
    30 days, never throws into a caller), the level (five options,
    keystore shell.log_level, default Information), the screen, the
    share text and its channel
  settings: a last "Help" section with "App log", through an onAppLog
    callback from the composition root
android: LogShare.kt channel, FileProvider in the manifest over
  res/xml/log_share_paths.xml (cache/shared_log/ only); no new
  dependency (V5: androidx.core already on the compile classpath)
```

Where to look first: `pass_log.rs` and the four `SyncState` methods in
`sync.rs`; `log_file.dart`; `app_logging.dart`; `main.dart`'s wiring.

## Acceptance Criteria

| Criterion | Evidence | Result |
|---|---|---|
| Settings has an entry that opens the log, newest record first | `settings_screen_test.dart` "Help is the last section, and its App log row opens the log"; `log_screen_test.dart` "the newest record is first"; frames `settings-help-row-*.png`, `log-screen-*.png`. Fails without the change: no row, no screen (the tests do not compile on the base). | pass |
| The person can choose the level; the choice survives a restart | `log_level_choice_test.dart` "a choice is read back by the next launch" (a second `LogLevelChoice` over the same keystore loads `errorsOnly`); `log_screen_test.dart` "the level is chosen from the screen and kept"; `app_logging_test.dart` "a record below the chosen level is not kept", "Off keeps nothing", "Everything in a release build keeps fine lines, which logcat does not show", "the root follows the choice as it moves" | pass |
| 5xx, 429, an unread status and a storage error each appear with what tells them apart | `application_log.rs` "a_push_the_server_refuses_is_said_with_its_status" (503, 429, 418: one warning line each, naming the code), "an_unread_status_names_its_kind_apart…" (`(unread answer)`), "a_storage_fault_in_a_pass_is_said_as_an_error_naming_the_storage" (error level, `(storage)`); the shell side: `app_logging_test.dart` "a line the core raises is kept at the core's level" (WARNING core: …HTTP 503) | pass |
| A failure on every pass appears once when it starts and once when it ends, with how many passes it lasted | `application_log.rs` "a_failure_on_every_pass_is_said_when_it_starts_and_when_it_ends": ten 503 passes raise one line; the completing pass raises one line containing "after 10 passes that ended" and "HTTP 503"; "passes_that_keep_completing_are_one_line"; unit tests in `pass_log.rs`. Would fail with a line per pass (count 10, not 1). | pass |
| Share off the phone as a text file, and clear it | `log_share_test.dart` "share hands the channel a text file with the header, oldest first" (file under cache/shared_log/, header lines, records oldest first), "a platform that cannot share is said to the caller"; `log_screen_test.dart` share hands every record oldest first, clear asks / a no keeps / a yes empties; `log_file_test.dart` "a cleared log is empty and takes the next record". The share sheet itself and a target receiving the file: Device check, not run. | pass on host; device step open |
| The log stays within 5 MB and 30 days | `log_file_test.dart` "the caps are 5 MB and 30 days", "past its size the oldest records go, and the newest stay" (at a 2000-byte cap, 40 records: file ≤ cap, newest kept, oldest gone), "records older than 30 days go when the file opens" | pass |
| No line carries note text, title, label, device name, server address, key material, recovery phrase or token; a test holds it for the core's sync failures | `application_log.rs` "no_line_of_a_failing_pass_carries_what_the_account_holds": an account with a marked title, body, checklist item and label; record passes and transfers answered 503, 429, 418, 500, an unreachable server, a storage fault and a background flush; at least six lines said; none contains a marker, `sync.test` or `device-token`. Shell calls read by hand (40-log.md); rule written in `mobile/CLAUDE.md` "Logging" and `doc/security.md`. | pass |

## Changes

```yaml
core/crates/keepclone-core/src/application/messages.rs: CoreEvent::Logged, LogLevel
core/crates/keepclone-core/src/application/pass_log.rs: new — the run and the words, unit tests
core/crates/keepclone-core/src/application/sync.rs: SyncState holds the two runs and pending lines; record_finished; record_transfer takes the refused count; the flush drains lines first
core/crates/keepclone-core/src/application/record.rs, transfer.rs: endings through SyncState; lines first in the step's events
core/crates/keepclone-core/src/application.rs: module, re-export
core/bindings/flutter/src/third_party/.../messages.rs: LogLevel stub
core/bindings/flutter/src/api.rs: start's doc (the lead's fold)
core/bindings/flutter/src/frb_generated.rs, mobile/packages/keepclone_core/lib/src/rust/**: regenerated
core/crates/keepclone-core/fixtures/golden-path/{pictures,sync}.json: the first pass's line
core/crates/keepclone-core/tests/application_log.rs: new; application_sync.rs: Logged allowed among a refused pass's moves
mobile/lib/log/**: new slice (8 files); mobile/test/log/**: 4 test files
mobile/lib/core/core_log_lines.dart: new; core_bindings.dart: version()
mobile/lib/app_logging.dart: two places; mobile/lib/main.dart: wiring, onAppLog through KeepcloneApp and PhaseRoute
mobile/lib/settings/settings_screen.dart: Help section, App log row, onAppLog
mobile/lib/settings/theme_mode_store.dart: doc — one of two preferences the shell keeps
mobile/test/**: callers given onAppLog; fake bindings answer version(); golden path decodes logged
mobile/android/...: LogShare.kt, MainActivity.kt registers it, manifest provider, res/xml/log_share_paths.xml
```

## Tests

```yaml
core:
  cargo fmt --check: clean
  cargo clippy --all-targets -- -D warnings: clean
  cargo test --no-fail-fast: 1830 passed, 0 failed, 60 ignored (102
    result lines); new: application_log.rs 8, pass_log.rs 6
  cargo build -p keepclone-flutter: ok
bindings:
  flutter_rust_bridge_codegen generate: run twice; md5 of
    frb_generated.rs and lib/src/rust/** identical across the two runs
  collisions: Account, Enrolment, SecureStore, Storage — the four the
    toolbox row names as one item reached two ways; no new key
  cd mobile/packages/keepclone_core && fvm flutter test: 20 passed
mobile:
  fvm dart format: clean on the committed tree
  fvm flutter analyze: No issues found
  fvm flutter test: 2184 passed, 0 failed
  fvm flutter build apk --debug: built; aapt dump of the merged
    manifest shows the FileProvider with authority
    dev.keepclone.keepclone.logshare
cairn arch check: no findings
random ids: the new core tests assert no id; not rerun 20 times
```

Before the change the new tests do not compile (no `CoreEvent::Logged`,
no `lib/log/`), so each can fail; the run test would fail with a line
per pass (10 lines, not 1), and the marker test with any line quoting
a marker.

## Frames

From a widget test (pinned Flutter's Roboto and Material Icons, phone
1080×2340 at 2.625), in `artifacts-fc9352ec/` in this task's
directory (ignored by the task's `.gitignore`):

```text
settings-help-row-light.png  settings-help-row-dark.png
log-screen-light.png         log-screen-dark.png
log-level-sheet.png          log-clear-question.png
log-empty.png                log-screen-font-2x.png
```

## Device check

Not run: the lead holds the emulator for another reviewer. Open steps
(plan step 7), against a packed library (`cargo ndk` row, then
`fvm flutter build apk --debug`):

1. Settings → App log: the screen opens, newest first.
2. Share → a mail or files app: the file arrives, opens with the header
   (app version, core version, made at, the no-content sentence) and
   the records oldest first. This is the only check of the
   FileProvider grant.
3. Force a server 5xx against your own stack (`backend/README.md`):
   one warning line "Notes sync: the server is not answering right now
   (HTTP 5xx) …", and one info line when it recovers.

## Documentation

```yaml
updated:
  - core/doc/architecture/application-api.md: Logged in "The events",
    the order paragraph, a new "The log's lines", the tests list
  - core/doc/slices/application/application.md: pass_log.rs
  - mobile/doc/architecture/log.md: new; with a trap for the
    FileProvider path, folder and authority
  - mobile/doc/architecture.md, architecture/settings.md
  - mobile/doc/slices/{README.md, log/, app/, settings/, core/core.md}
  - mobile/CLAUDE.md "Logging": two places, the core's lines, what a
    line may not carry
  - doc/security.md "On the device": the shared log
  - doc/toolbox.md: the APK row's "the core writes to neither"
left alone:
  - no new toolbox row: no new command
  - ADR-0032: the status and its endings are unchanged
```

## Follow-up

- The device steps above.
- V12 (the lead's): whether U015's "report it to whoever runs your
  server" sentence also names Settings → App log is U015's wording.

## Noticed

- A `CoreRefused(Failure.labelNameTaken)` prints the label's name
  through its `toString`; nothing logs that refusal today, but a later
  `_logger.warning('… $error')` on the labels screen would.
- An error's Display can quote a SQLite or Loro message (plan's Risk);
  no driven fault quotes content.
- Folded: `api.rs`'s doc on `start` said the path is read by the first
  call only; since B047 a start over a dead thread reads it too.
