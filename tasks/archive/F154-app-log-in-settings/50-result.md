# Result — F154: a log on the phone, read and shared from Settings

Branch `feat/F154-app-log-in-settings`, one commit `1b1a9d03` on main
`02de26ec` — the change accepted in round 2 as `f221a5ac`, rebased
with no conflict and no edit (round 1's fixes are folded into the
commit first reviewed as `fc9352ec`) — committed in the slot under the
lead's brief. The brief took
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
a secret; a core test holds that over marked content, and a core
refusal's text now names its case alone, since a failure can carry a
label's name. Clear also removes the last shared copy, and a record
written before the level is read waits for it.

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
    keystore shell.log_level, default Information; records written
    before it is read wait for it), the screen (Clear also removes the
    last shared copy), the share text and its channel
  lib/core/core_client.dart: CoreRefused's text names the failure's
    case alone (a failure can carry a label's name);
    notes/pictures/blob_image.dart spells the two hashes it needs
  settings: a last "Help" section with "App log", through an onAppLog
    callback from the composition root
android: LogShare.kt channel, FileProvider in the manifest over
  res/xml/log_share_paths.xml (cache/shared_log/ only), the link also
  on the intent's ClipData so the share sheet's preview is granted it;
  no new dependency (V5: androidx.core already on the compile
  classpath)
```

Where to look first: `pass_log.rs` and the four `SyncState` methods in
`sync.rs`; `log_file.dart`; `app_logging.dart`; `main.dart`'s wiring.

## Acceptance Criteria

| Criterion | Evidence | Result |
|---|---|---|
| Settings has an entry that opens the log, newest record first | `settings_screen_test.dart` "Help is the last section, and its App log row opens the log"; `log_screen_test.dart` "the newest record is first"; frames `settings-help-row-*.png`, `log-screen-*.png`. Fails without the change: no row, no screen (the tests do not compile on the base). | pass |
| The person can choose the level; the choice survives a restart | `log_level_choice_test.dart` "a choice is read back by the next launch" (a second `LogLevelChoice` over the same keystore loads `errorsOnly`); `log_screen_test.dart` "the level is chosen from the screen and kept"; `app_logging_test.dart` "a record below the chosen level is not kept", "Off keeps nothing", "Everything in a release build keeps fine lines, which logcat does not show", "the root follows the choice as it moves", "a record written before the level is read waits for it" (a stored "off" keeps no startup line) | pass |
| 5xx, 429, an unread status and a storage error each appear with what tells them apart | `application_log.rs` "a_push_the_server_refuses_is_said_with_its_status" (503, 429, 418: one warning line each, naming the code), "an_unread_status_names_its_kind_apart…" (`(unread answer)`), "a_storage_fault_in_a_pass_is_said_as_an_error_naming_the_storage" (error level, `(storage)`); the shell side: `app_logging_test.dart` "a line the core raises is kept at the core's level" (WARNING core: …HTTP 503) | pass |
| A failure on every pass appears once when it starts and once when it ends, with how many passes it lasted | `application_log.rs` "a_failure_on_every_pass_is_said_when_it_starts_and_when_it_ends": ten 503 passes raise one line; the completing pass raises one line containing "after 10 passes that ended" and "HTTP 503"; "passes_that_keep_completing_are_one_line"; unit tests in `pass_log.rs`. Would fail with a line per pass (count 10, not 1). | pass |
| Share off the phone as a text file, and clear it | `log_share_test.dart` "share hands the channel a text file with the header, oldest first" (file under cache/shared_log/, header lines, records oldest first), "a platform that cannot share is said to the caller"; `log_screen_test.dart` share hands every record oldest first, clear asks / a no keeps / "a yes empties the log and removes the shared copy"; `log_share_test.dart` "the copy a share wrote is removed when asked…"; `log_file_test.dart` "a cleared log is empty and takes the next record". On the emulator (reviewer, round 1, at `fc9352ec`): Messages attached the shared file. The ClipData fix for the sheet's preview is not seen on a device. | pass |
| The log stays within 5 MB and 30 days | `log_file_test.dart` "the caps are 5 MB and 30 days", "past its size the oldest records go, and the newest stay" (at a 2000-byte cap, 40 records: file ≤ cap, newest kept, oldest gone), "records older than 30 days go when the file opens" | pass |
| No line carries note text, title, label, device name, server address, key material, recovery phrase or token; a test holds it for the core's sync failures | `application_log.rs` "no_line_of_a_failing_pass_carries_what_the_account_holds": an account with a marked title, body, checklist item and label; record passes and transfers answered 503, 429, 418, 500, an unreachable server, a storage fault and a background flush; at least six lines said; none contains a marker, `sync.test` or `device-token`. Shell: `CoreRefused`'s text names the case alone — `core_client_test.dart` "a refusal names its case and none of what it carries", `app_logging_test.dart` "a refusal that carries a label name is kept without it"; every call read by hand (40-log.md); rule in `mobile/CLAUDE.md` "Logging" and `doc/security.md`. | pass |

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
mobile/lib/core/core_client.dart: CoreRefused.toString names the case alone
mobile/lib/notes/pictures/blob_image.dart: the broken-picture line spells its two hashes itself
mobile/test/**: callers given onAppLog (main's new T059 call sites too); fake bindings answer version(); golden path decodes logged
mobile/android/...: LogShare.kt (link also as the intent's ClipData), MainActivity.kt registers it, manifest provider, res/xml/log_share_paths.xml
```

## Tests

At `1b1a9d03` (on `02de26ec`):

```yaml
core:
  cargo fmt --check: clean
  cargo clippy --all-targets -- -D warnings: clean
  cargo test --no-fail-fast: 1830 passed, 0 failed, 60 ignored (102
    result lines); new: application_log.rs 8, pass_log.rs 6
  cargo build -p keepclone-flutter: ok
  wasm row: cargo build and cargo clippy -D warnings --target
    wasm32-unknown-unknown -p keepclone-wasm, both exit 0 (at
    f221a5ac; main's move since touched no core file)
bindings:
  flutter_rust_bridge_codegen generate: run twice; md5 of 9 files,
    diff 0 lines; git status clean after both
  collisions: Account, Enrolment, SecureStore, Storage — the four the
    toolbox row names as one item reached two ways; no new key
  cd mobile/packages/keepclone_core && fvm flutter test: 20 passed
    (round 0; the core did not change in round 1)
mobile:
  fvm dart format .: 263 files, 0 changed
  fvm flutter analyze: No issues found
  fvm flutter test: 2237 passed, 0 failed
  fvm flutter build apk --debug: built at f221a5ac (LogShare.kt compiles); round 0's
    aapt dump showed the FileProvider, authority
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
directory (ignored by the task's `.gitignore`). Round 1 changed no
screen, so they stand for `1b1a9d03`:

```text
settings-help-row-light.png  settings-help-row-dark.png
log-screen-light.png         log-screen-dark.png
log-level-sheet.png          log-clear-question.png
log-empty.png                log-screen-font-2x.png
```

## Device check

Not run by the executor: the lead holds the emulator. The round 1
reviewer ran these at `fc9352ec` (40-log.md, "Device check"): the
screen, the level surviving a restart, a 503 run as two lines, and the
share reaching Messages. The round 2 reviewer ran the share again on
the emulator at `f221a5ac`, the change `1b1a9d03` carries unedited
(40-log.md, round 2: the ClipData fix and Clear removing
`cache/shared_log/keepclone-log.txt`). The steps, against a
packed library (`cargo ndk` row, then `fvm flutter build apk --debug`):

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

- Fixed in round 1: `CoreRefused`'s text printed every field of its
  failure, a label's name included (`labelNameInUse`); it names the
  case alone now.
- A shell log line that printed a refusal (`sync_clock`, the tile's
  retry, the caret) now names its case without its fields, so
  `Failure.internal`'s message no longer reaches those lines; the core's
  own line for a pass says the same error.
- The drawer's "Help & feedback" is a not-built placeholder (the
  reviewer's note to the lead, against V9's reason).
- An error's Display can quote a SQLite or Loro message (plan's Risk);
  no driven fault quotes content.
- Folded: `api.rs`'s doc on `start` said the path is read by the first
  call only; since B047 a start over a dead thread reads it too.
