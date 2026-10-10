# Plan — F154: a log on the phone, read and shared from Settings

Read at main `6f0ea8a6`. U015 (the sync-status side of RFC013) is
prepared beside this task and edits the same core files; see
Boundaries and Risks.

## Open to veto

| # | Default taken | Rejected alternative, and why |
|---|---|---|
| V1 | The core hands its log lines to the shell as a new event, `CoreEvent::Logged { level, line }`, raised in the application layer where a pass's ending is recorded. The shell writes them into its one log. | (a) A `log` or `tracing` facade in the crates, forwarded over a new `StreamSink` in `api.rs`: a new dependency, a global logger that parallel tests cannot capture one test at a time, and a hand-written `api.rs` change. (b) The shell logs `PassFinished` itself: the rule "which ending is worth a line" would be written once per shell, against P001 r3. (c) A second file the core writes: two files, two caps, one viewer merging them. |
| V2 | A pass's ending is logged when it differs from the last one logged for that pass kind (record pass and exit flush share one, the transfer has its own) in this run, and always for the first one in a run. The line that ends a run of equal endings says how many passes it lasted. `Cancelled` is never logged. | A line per pass: at one pass every 5 seconds a week of 5xx is about 120,000 lines and pushes the start of the failure out of a 5 MB file. |
| V3 | Levels: `Completed` (first in a run, or after a failure) and `Unreachable` are information; `ServerUnavailable`, `UpgradeRequired`, `SignedOut`, an unread status and a refused picture upload are warnings; a fault on this phone (storage, a record that does not read, the keyring) is an error. | Offline as a warning: being offline is an expected state here (root `CLAUDE.md`). |
| V4 | The log leaves the phone as a plain-text file through Android's share sheet, opened by a small Kotlin channel in this app (as `SensitiveClipboard.kt` already is) with a `FileProvider`. | (a) `share_plus`: a new pub dependency for one intent. (b) The clipboard: the whole log lands in clipboard history and keyboard suggestions (B059), and large text is cut off. |
| V5 | If `androidx.core`'s `FileProvider` is not on the app module's compile classpath, declare `androidx.core:core` at the version the build already resolves (`image_picker` packs it). No new library enters the APK. | Writing a `ContentProvider` by hand: more code than the dependency line. |
| V6 | The shared file is text, oldest record first, with a header: app version, core version, when it was made, and one line saying the log holds no note content. Times carry their UTC offset. The stored file stays JSON lines, as that app's. | Sharing the JSON lines as stored: the person and an operator read it in a mail client. |
| V7 | Five levels: Everything, Information (default), Warnings and errors, Errors only, Off; mapped to `package:logging`'s `ALL`, `INFO`, `WARNING`, `SEVERE`, `OFF`. Kept in the keystore under `shell.log_level`, read before `runApp` like the theme. Logcat keeps today's levels. | that app's seven: debug, trace and fatal have no lines here to tell apart. `Off` by default: the first report would be empty. |
| V8 | Caps: 5 MB and 30 days. | that app's 7 days: RFC013 turns the icon red after 7 days, and the first failure's line would be gone exactly then. |
| V9 | The row sits in Settings under a new last section, "Help", titled "App log". The log screen, its level choice, share and clear live in a new shell slice `log`; Settings reaches it through a callback the composition root hands in, as it does the recovery kit. | Keep's place, a drawer entry "Help & feedback": the app has no help pages, and the task names Settings. |
| V10 | No server address and no account id in the log. The operator knows both; a log sent to the maintainer of a self-hosted install would tell them where that server is. | Logging the address: the person can say it in their message if they want to. |
| V11 | Clearing asks first, with the shared yes-or-no question. | Clearing at once: a person about to share the log can lose it by a slip. |
| V12 | No link from the sync screen to the log here. U015's sentence says "report it to whoever runs your server"; whether it also names Settings → App log is U015's wording. | A "Share log" button beside that sentence: it is U015's screen, and RFC013 kept "report it" as words. Reported to the lead. |
| V13 | No `depends_on: U015`. The two must not be executed at the same time (both edit `application/sync.rs` and `record.rs` and regenerate the bindings); whichever lands second regenerates on top of the first. | `depends_on: U015`: F154 would wait for U015's acceptance, though the two only share files, not behaviour. |

## What a line may carry

```yaml
may:
  - time, level, the logger's name, the message
  - app version, core version
  - HTTP status codes; a PassOutcome's case and its numbers
  - error kinds, and the core's error messages (AccountError's Display,
    which names SQLite's message for a storage fault)
  - counts: passes, rows, pictures
  - record ids and blob hashes: random or derived from ciphertext, and
    what the server already stores
must not:
  - note text, titles, checklist items, label names, device names
    (all are sealed content; ADR-0001, doc/security.md)
  - the server's address, the account id (V10)
  - key material, the passphrase, the recovery phrase, the device token
  - a Reply or Note printed whole: freezed toString prints every field
binds: ADR-0001, ADR-0008 (the device token stays in the keystore),
  P001 (the rule lives in the core), ADR-0032 (the endings the log
  names are the ones the status reads), doc/security.md "On the device"
```

## Analysis

```yaml
shell logging today:
  mobile/lib/app_logging.dart:33-38   one root listener, debugPrint only;
    root level INFO in release, ALL in debug
  mobile/lib/main.dart:47-60          bootstrapLogging first, then the
    keystore read for the theme, then BridgeCoreClient.starting
  about 20 _logger calls under lib/; they now reach a file a person
    shares, so each is read against "What a line may carry"
core endings, the sites a line is decided at:
  core/crates/keepclone-core/src/application/record.rs:215-232
    record pass ended / refused
  application/sync.rs:374-395         exit flush ended / refused
  application/sync.rs:110-140         record_refusal, record_transfer_refusal,
    record_transfer (rejected uploads are a Vec of hashes, no status)
  application/transfer.rs:172, 193-204  transfer refused / ended
  application.rs:1093-1107            refusal(): every other AccountError
    becomes Failure::Internal { message: Display }
  keepclone-sync/src/http.rs:154-160  429 and 5xx -> ServerUnavailable
    { status }; an unread status -> SyncError::UnexpectedStatus
  account.rs:736-790                  AccountError and its Display
events:
  application/messages.rs:1038        CoreEvent; PassFinished at 1104
  mobile/lib/core/bridge_core_client.dart:37-41  one broadcast stream;
    a listener added before Command.start misses nothing
settings:
  mobile/lib/settings/settings_screen.dart:24-36  onRecoveryKit, the
    callback pattern; rows at 141-168
  mobile/lib/settings/theme_mode_store.dart  the keystore pattern
android:
  mobile/android/app/src/main/kotlin/dev/keepclone/keepclone/
    MainActivity.kt:28-34, SensitiveClipboard.kt  the channel pattern
  mobile/android/app/build.gradle.kts:72  no androidx.core declared
```

## Implementation Strategy

```text
SD  a push answered 503, twice, then 200
core (application)                    shell
 record pass ends ServerUnavailable 503
  first in run / differs -> Logged{Warning, "record pass: server 503"} ─► Logger('core') ─► root listener
 next pass ends 503      -> same, count it, no event                          ├─► logcat (today's levels)
 next pass Completed     -> Logged{Info, "record pass completed after         └─► LogFile (person's level,
                              2 passes that ended server 503"}                       JSON lines, 5 MB, 30 days)
                                                                   Settings ─ App log ─► LogScreen: read, level,
                                                                                         share (Kotlin), clear
```

Core:
- `messages.rs`: `CoreEvent::Logged { level, line }` and a level enum
  with four cases (debug, info, warning, error). Check the bare name
  against "A type's bare name has to be unique across everything
  scanned" (`core/doc/architecture/bindings.md`).
- One function decides, from the ending and the slot's last logged
  ending, whether a line is raised and its words (V2, V3); every site
  under Analysis that records an ending goes through it, so a new site
  cannot skip it. It reads the `AccountError` before `refusal()`
  consumes it. Its state sits in `SyncState` beside the endings.
- Regenerate the binding (`doc/toolbox.md`).

Shell:
- `lib/core/`: forward each `Logged` to `Logger('core')` at the mapped
  level. Attached in `main()` before the first `Command.start`.
- New slice `log` (`lib/log/**`, `test/log/**`): the file sink (JSON
  lines, writes in order, caps), the level store, the screen, the
  share channel's Dart half. A write that fails goes to logcat and
  never throws into a caller.
- `app_logging.dart`: the root listener feeds logcat and the file; the
  root level is the lower of the two thresholds.
- Settings: a "Help" section with the "App log" row and an `onAppLog`
  callback; `main.dart` pushes the log screen.
- Android: `LogShare` channel, a `<provider>` in the manifest, an
  `xml/` paths file for the cache directory the shared file is written
  to.

## Files to Modify

```yaml
core/crates/keepclone-core/src/application/messages.rs:  Logged, level enum
core/crates/keepclone-core/src/application/sync.rs:      the decision, its state
core/crates/keepclone-core/src/application/record.rs:    endings through it
core/crates/keepclone-core/src/application/transfer.rs:  endings through it
core/crates/keepclone-core/tests/:                        the claims below
core/bindings/flutter/src/frb_generated.rs, mobile/packages/keepclone_core/:
                                                          regenerated
mobile/lib/core/ (one new file or bridge_core_client.dart): Logged -> Logger
mobile/lib/log/**, mobile/test/log/**:                    new slice
mobile/lib/app_logging.dart, mobile/lib/main.dart:        two destinations, wiring
mobile/lib/settings/settings_screen.dart:                 Help section, row
mobile/android/app/src/main/kotlin/dev/keepclone/keepclone/LogShare.kt,
  MainActivity.kt, AndroidManifest.xml, res/xml/:         share sheet
mobile/doc/slices/log/{meta.yml,log.md}, slices/README.md,
  slices/app/meta.yml:                                    the new slice and edge
mobile/doc/architecture/log.md (new), mobile/doc/architecture.md index,
  mobile/doc/architecture/settings.md:                    the log, the row
mobile/CLAUDE.md "Logging":                               two destinations; the core's lines
core/doc/architecture/application-api.md "The events":    Logged
doc/security.md "On the device":                          what a shared log carries
doc/toolbox.md:                                           only if a new command is run
```

## Task Checklist

1. Check the assumptions below against the tree; U015 may have moved
   the ending sites.
2. Core: the event, the decision, the sites, the tests. Core gate green.
3. Regenerate; `fvm flutter analyze` names every exhaustive `switch`
   over `CoreEvent` that needs the new case.
4. Shell: forwarding, the `log` slice, two destinations, the level
   store, the screen, Settings row, wiring. Read every existing
   `_logger` call against "What a line may carry"; fix what breaks it.
5. Android: channel, provider, paths.
6. Docs as listed; `cairn arch check` for the new slice.
7. On a phone or the emulator (only there): open Settings → App log,
   share to a mail or files app, and confirm the file arrives with the
   header and records; force a server 5xx against your own stack
   (`backend/README.md`) and see one warning line.

Claims the tests must prove (the executor picks how):

```yaml
core:
  - a push answered 503, one answered 429 and one with a status this
    build does not read each raise a Logged line naming the status
  - a storage fault in a pass raises an error-level line naming the kind
  - ten passes ending the same raise one line; the pass that ends
    differently raises one line naming how many it followed
  - over an account holding a note, a label and a checklist item each
    with a distinctive marker, no Logged line of any failing pass above
    carries a marker
shell:
  - a Logged event reaches the log file at the mapped level
  - a record below the chosen level is not written; the choice is read
    back after a restart; Off writes nothing
  - Everything in a release build writes FINE lines; logcat in release
    still shows INFO and above only
  - the screen lists newest first
  - past 5 MB the oldest records go; records older than 30 days go
  - clear asks, then leaves an empty log that takes the next record
  - share hands the channel a text file with the header, oldest first
  - Settings shows the App log row and its tap calls onAppLog
  - two writes started together land as two whole lines
```

## Boundaries

```yaml
- no change to the sync status, its words, the sync screen, or the
  instant U015 adds: status.rs, sync_words.dart, sync_screen.dart and
  the sync widgets are U015's
- the endings' recording keeps its behaviour: is_offline,
  last_attempt_failed and the status they feed answer exactly as before
  (ADR-0032); the log reads the endings, it does not change them
- no logging crate, no global logger in the core; no edit to api.rs
- logcat keeps today's levels and lines
- no clipboard copy of the whole log
- Settings depends on the core and a callback only; it does not import
  lib/log/
- frontend/ untouched
```

## Definition of done

```yaml
product checks (doc/toolbox.md):
  - cd core && cargo fmt --check; cargo clippy --all-targets -- -D warnings; cargo test
  - cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
  - cd core && cargo build -p keepclone-flutter
  - cd mobile && fvm dart format .; fvm flutter analyze; fvm flutter test
  - cairn arch check
  - the emulator row (step 7), against a packed library
assumptions about the tree:
  - every place a pass's ending is recorded is one of record.rs,
    sync.rs (flush, record_* methods) and transfer.rs, as listed
  - no CoreEvent variant named Logged and no type named LogLevel exist
  - the shell has no file sink and no FileProvider today
  - only main.dart calls bootstrapLogging
  - Dart switches over CoreEvent that list cases are the seven files
    grep finds for CoreEvent_ under mobile/lib
```

## Risks

```yaml
- a free-text error message (a Loro or rusqlite message inside
  AccountError's Display) could one day quote content; the marker test
  covers the faults it drives, not every message. Shows as: a marker in
  a line; the answer is to log the kind alone for that variant
- U015 lands first and moves the ending sites: the decision function
  has to sit where U015 left them; a site missed shows as a failing
  pass with no line
- regeneration conflicts with U015's: never run the two at once (V13)
- FileProvider grant: a share target that cannot read the URI shows an
  empty attachment; only the phone step sees it
- the start line is INFO: with "Warnings and errors" chosen, runs are
  not separated in the file; accepted, the times separate them
```
