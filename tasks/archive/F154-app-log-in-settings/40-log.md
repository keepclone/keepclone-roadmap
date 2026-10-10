# Log — F154

Executed under the milestone lead in slot `agent2`, branch
`feat/F154-app-log-in-settings` cut from main `a97739c6`. The lead's
brief takes over the status commands, `roady task review` and the
store commit; this session commits in keepclone with the maintainer's
permission passed on by the lead.

## Assumptions about the tree, checked at a97739c6

The plan was read at `6f0ea8a6`; U015, T055, B225, B165, B047 and T085
have landed since.

```yaml
every place a pass's ending is recorded is record.rs, sync.rs, transfer.rs:
  held. `grep last_ending =|last_transfer_ending =|record_refusal|
  record_transfer` under core/crates finds record.rs record_ended and
  record_refused, sync.rs flush (record_pass, record_refusal) and the
  three SyncState methods, transfer.rs ended and after_step's Err arm.
  U015 added record_pass's "a flush that asked the server nothing is no
  ending" early return; the log follows the same rule, since it reads
  the endings.
no CoreEvent::Logged and no type LogLevel:
  held; grep finds neither under core/ or mobile/.
the shell has no file sink and no FileProvider:
  held; no IOSink, openWrite or FileProvider under mobile/lib or
  mobile/android/app/src; build.gradle.kts declares no androidx.
only main.dart calls bootstrapLogging:
  held for lib/ (test/app_logging_test.dart calls it too, as a test).
switches over CoreEvent_ are the seven files grep finds:
  held; main.dart, copy_review_screen.dart, picture_arrivals.dart,
  sync_running.dart, open_note_editor.dart, open_notes_view.dart,
  notes_list_screen.dart.
```

None changes the plan. V13's "not with U015 at the same time" no longer
applies: U015 is on main.

The lead's fold: `api.rs`'s doc on `start` says the database path is
read by the first call only; since B047 a start over a dead thread
reads it too. The Boundary "no edit to api.rs" is about the API's
shape; the lead asked for this doc comment, so it is corrected here.

## Execution

- **Where a line sits among a step's events.** The plan did not say.
  Placed first in the step or flush that ended the pass, so the status
  stays that step's summary and `PassFinished` its last event; the
  existing tests that read `[.., StatusChanged, PassFinished]` at the
  tail hold. One sync test lists the event kinds a refused pass may
  raise ("only moves"); `Logged` was added to it.
- **The golden path fixtures move.** `pictures.json` and `sync.json`
  record a first pass's events, which now carry `Notes sync: completed`
  and `Pictures sync: completed`. Filled in by hand from the replay's
  failure, as the toolbox row says; `test/support/golden_path.dart`
  decodes `logged`.
- **Lines are kept in `SyncState`, not returned.** The ending sites
  call the same `SyncState` methods they did; each method hands the
  ending to its pass's run, and the step that raises events drains the
  lines first. A site that forgot to drain would deliver its line with
  the next step's, not lose it. `record_transfer` takes the count of
  refused uploads instead of a bool, for the line's words; the status
  reads it as before (`> 0`).
- **An unreachable server is one ending** whether the pass answered
  `Unreachable` or ended in `AccountError::Unreachable`, as the status
  already treats them, so the two do not split a run.
- **Debug** stays in `LogLevel` per V1, though nothing in the core
  raises it yet.
- **The log level is read with the theme**, before `runApp`, on the
  same keystore worker. Noted under the theme trap in
  `mobile/doc/slices/app/app.md`.
- **The core version for the share header** needed a free function the
  seam did not expose: `CoreBindings.version()` was added, and the two
  test bindings in `core_client_test.dart` answer it.
- **V5 held without a dependency line**: `fvm flutter build apk
  --debug` compiles `LogShare.kt` against `androidx.core`'s
  `FileProvider` as the tree stands, and the merged manifest shows the
  provider.
- **Every existing `_logger` call was read** against "What a line may
  carry" (20 calls). None prints content. One latent hazard: a
  `CoreRefused` holding `Failure.labelNameTaken` prints the label's
  name through its `toString`; no call logs that refusal today.
- Frames were rendered by a temporary widget test (Roboto and Material
  Icons loaded from the pinned Flutter), not committed.

## 2026-10-10 — reviewer, round 1

Read at `fc9352ec` in slot `agent2`, base `a97739c6`. Exit: **back**,
for three small fixes; no criterion is broken today.

### Findings

1. **A core refusal's error text carries its payload, and two docs say
   it does not** (medium; privacy, written rule). `LogEntry.of`'s doc
   says an error kept through `toString` "for a core refusal names its
   case and none of its payload"; `mobile/doc/architecture/log.md`
   says the same of `CoreRefused`. `CoreRefused.toString` is
   `'CoreRefused($failure)'`, and the generated `toString` prints every
   field:
   `grep -n "Failure.labelNameInUse(name:" .../messages.freezed.dart`
   → `8363: return 'Failure.labelNameInUse(name: $name, labelId: $labelId)';`.
   No call logs that refusal today (read all 20 calls), but the file a
   person shares now keeps `record.error`, and the doc tells the next
   developer the opposite of what happens. `mobile/CLAUDE.md`
   "Logging" says an exception holding a reply names its cases and
   none of its payload; `CoreRefused` does not. Answer wanted: make
   `CoreRefused.toString` name the failure's case only, as
   `CoreAnsweredOtherwise` does, with a test over `labelNameInUse`; or
   correct both docs. The first is a fold inside this task's files.
2. **The share sheet itself is refused the link** (low). On the
   emulator, each share logs
   `W/ContentProviderHelper: Permission Denial: opening provider
   androidx.core.content.FileProvider from ProcessRecord{…
   com.android.intentresolver …} that is not exported` (6 times). The
   target still reads the file (Messages attached
   `keepclone-log.txt, 1.36 kB`), so the share works; the sheet gets no
   preview. The usual cure is a `ClipData` with the link on the inner
   intent in `LogShare.kt`.
3. **Clear leaves the last shared copy on the phone** (low). After
   Clear, `adb shell run-as dev.keepclone.keepclone ls -l
   cache/shared_log` → `keepclone-log.txt 1362 … 17:26`, while the
   question says "Everything recorded on this phone so far is
   removed." The copy is private to the app; the sentence is not true
   until it goes.

Nit: "Off" and "Warnings and errors" still keep the startup line
(`INFO main: keepclone 0.1.0 starting`) on every launch, because it is
written before the level is read; `main.dart`'s doc says so. Seen on
the emulator after a restart with "Warnings and errors" chosen.

Note for the lead, not against V9: the drawer already has a
"Help & feedback" entry, a not-built-yet placeholder
(`lib/notes/list/widgets/notes_drawer.dart:119-121`). V9's reason
"the app has no help pages" missed it; a person looking where Keep
puts help finds a dead entry, while the log is in Settings → Help.

### Criteria

| Criterion | Shown | By |
|---|---|---|
| Settings entry opens the log, newest first | yes | tests pass; on the emulator Settings → Help → App log, newest first |
| Level chosen, survives a restart | yes | emulator: "Warnings and errors" read back after `am force-stop` and start; INFO core lines then not kept |
| 5xx, 429, unread status, storage error told apart | yes | `application_log.rs` passes; emulator: `WARNING core: Notes sync: the server is not answering right now (HTTP 503) …` |
| Repeating failure is one line at start and one at end with a count | yes | mutation below; emulator: 9 requests answered 503, one warning line, then "after 8 passes that ended: … (HTTP 503)" |
| Share as a text file; clear | yes, with findings 2 and 3 | emulator: share sheet "Sharing 1 file keepclone-log.txt", Messages attached it; Clear asked, then "Nothing recorded yet.", `app_log.jsonl` 0 bytes |
| 5 MB and 30 days | yes | `log_file_test.dart`; mutation below |
| No content in a line; a test holds it for the core | yes, with finding 1 | mutations below; the shared file on the emulator holds neither the marked title nor body nor the server address |

### Gates, run at the tip

```yaml
core:
  cargo fmt --check: exit 0
  cargo clippy --all-targets -- -D warnings: exit 0
  cargo test --no-fail-fast: 102 result lines, 1830 passed, 0 failed, 60 ignored
  cargo build -p keepclone-flutter: ok
  wasm (messages.rs changed): cargo build and cargo clippy -D warnings
    --target wasm32-unknown-unknown -p keepclone-wasm: both exit 0
bindings:
  flutter_rust_bridge_codegen generate, twice: md5 of 9 files, diff 0
    lines; git status clean after both (the committed output is what
    the generator writes)
  collisions: Enrolment, Storage, Account, SecureStore; perl line prints
    nothing
mobile:
  fvm dart format .: 261 files, 0 changed
  fvm flutter analyze: No issues found
  fvm flutter test: 2184 passed
  merged manifest (aapt xmltree): androidx.core FileProvider, authority
    dev.keepclone.keepclone.logshare, exported false; no change to
    build.gradle.kts, pubspec.yaml or pubspec.lock
cairn arch check: no findings
```

### Mutations (each restored; slot clean after)

```yaml
pass_log.rs, 503 words + " at https://sync.test":
  no_line_of_a_failing_pass_carries_what_the_account_holds FAILED
  ("sync.test in Notes sync: … (HTTP 503) at https://sync.test …")
pass_log.rs, storage kind + " title-marker-q7":
  same test FAILED ("title-marker-q7 in Notes sync: failed (storage …")
pass_log.rs, run guard disabled (a line per pass):
  a_failure_on_every_pass_… and passes_that_keep_completing_… FAILED
kept_log.dart, threshold check removed:
  "a record below the chosen level is not kept", "Off keeps nothing" FAILED
log_file.dart, trim after a write disabled:
  "past its size the oldest records go" FAILED
```

The core lines can carry only what the endings carry: status codes,
error kinds and `AccountError`'s Display. I read every variant a pass
can end in (`account.rs` 740-826, `keepclone-sync` `error.rs`): none
holds a title, a label name, an address or a token;
`StorageError::Database` quotes SQLite's message, the plan's residual.
The share header holds app version, core version, the time with its
UTC offset and the no-content sentence; no device, account or server.
No `FlutterError.onError` or zone handler feeds the logger, so
framework errors (which can quote widget text) do not reach the file.

### Boundaries and the executor's extras

- Held: no change to `status.rs`, sync words or screen; endings'
  recording unchanged (the status tests pass, `record_transfer` reads
  `> 0`); no logging crate; `api.rs` changed in its `start` doc only;
  logcat keeps its levels (the core's lines join it under `core`, as
  the plan's diagram has it); no clipboard; `lib/settings/` imports
  nothing under `lib/log/`.
- Golden path fixtures: needed, since the first pass now raises
  `logged`; the core replay and the Dart decoder both pass.
- `CoreBindings.version()`: the header needs the core's version; one
  method on the seam, both fakes answer it. Sound.
- B047 fold: true at the tip; `actor.rs` `start_in` spawns afresh when
  `is_alive()` is false.

### Device check

Emulator `emulator-5554`, debug APK of `fc9352ec` with the core packed
by `cargo ndk -t x86_64 … build --release -p keepclone-flutter` (x86_64
only, the emulator's ABI). Own stack `keepclone-f154r` on `:8154`,
`adb reverse tcp:8154`.

- Signed out of the old account in the app, created a new account on
  `:8154`, wrote a note titled `ReviewTitleMarkerQ7` with body
  `ReviewBodyMarkerK2`.
- Stopping the database gave "could not be reached" (the server
  answered too late), not a 5xx. So the backend was stopped and a
  small local server answered 503 to everything on `:8154`
  (scratchpad script). One `WARNING core: … (HTTP 503) (after 6
  passes …)` line, then silence over 9 requests answered 503. With the
  stack back: `INFO core: Notes sync: completed (after 6 passes that
  ended: the server could not be reached)`.
- Settings → Help → App log showed the lines newest first. Share
  opened the system sheet on `keepclone-log.txt`; Chrome's first run
  swallowed the share; Messages attached the file (1.36 kB), not sent.
  The file read by `run-as` has the header and the records oldest
  first, with no marker and no server address.
- Level: "Warnings and errors" survived a force-stop and start; set
  back to Information. Clear asked first, then emptied the log.
- Not done: a 429 and a storage fault on the device (host tests cover
  them); a mail app (none on the emulator).
- Left: the app signed in to an account on `:8154`, a stack now taken
  down (`down -v`), so it reads "could not be reached"; the `:8154`
  reverse removed, `tcp:8080` reverse in place, Wi-Fi on. A Messages
  draft to 551234 with the log attached may remain.

## Review round 1

2026-10-10 — executor, answering round 1.

- **Rebase onto `be168c67`**: no textual conflict, `main.dart` merged
  on its own. Five call sites main added in `phase_route_test.dart`
  and `no_secret_is_rendered_test.dart` (T059's) built `PhaseRoute` or
  `KeepcloneApp` without `onAppLog`; given the no-op `_noLog` as the
  others have. Folded into the one commit, so it compiles on its own.
- **Finding 1 (fixed)**: `CoreRefused.toString` now names the failure's
  case only (`CoreRefused(Failure_LabelNameInUse)`), as
  `CoreAnsweredOtherwise` does. Tests: `core_client_test.dart` "a
  refusal names its case and none of what it carries";
  `app_logging_test.dart` "a refusal that carries a label name is kept
  without it" (neither the file nor logcat holds the name).
  `mobile/CLAUDE.md` "Logging" now names `CoreRefused` and `Failure`;
  `log.md` says why.
- **Finding 2 (fixed, not seen on a device)**: `LogShare.kt` sets the
  link as the intent's `ClipData` as well as `EXTRA_STREAM`; a trap in
  `log.md` says why. The intent's `ClipData` is not the clipboard. The
  debug APK builds; whether the six "Permission Denial" lines are gone
  needs the emulator, which this session does not hold.
- **Finding 3 (fixed)**: Clear empties the file and then calls
  `LogShare.forgetCopy()`, which deletes `cache/shared_log/
  keepclone-log.txt` when it is there. Not after a share: the target
  may still be reading it. Tests: `log_share_test.dart` (the copy is
  gone after the call, a second call is harmless), `log_screen_test.dart`
  (a yes removes the copy).
- **Nit (folded)**: `KeptLog` holds records written before
  `LogLevelChoice.known` completes, with their time, and keeps them only
  if the level read keeps them. Test: `app_logging_test.dart` "a record
  written before the level is read waits for it" (stored "off" keeps
  nothing, stored "information" keeps the startup line). `main.dart`'s
  doc and `log.md` say so.
- The reviewer's note on the drawer's "Help & feedback" placeholder is
  the lead's (V9); not touched.
- No screen changed: no new frames.
- 2026-10-10 lead: review round 1 at fc9352ec, exit back, 3 findings (medium, privacy and the mobile logging rule: CoreRefused's text prints every field of the failure, so a label's name can reach the shared file while two docs say a refusal names only its case; low: the share sheet is refused the file link, no preview, cured by a ClipData on the intent; low: Clear leaves the last shared copy under cache/shared_log/) plus a nit (the startup line is kept before the level is read). No RFC. The reviewer ran every gate, five privacy mutations and the device step on the emulator with its own stack. Main moved to be168c67 (T059 edits main.dart too): the branch rebases.

## 2026-10-10 — reviewer, round 2

Read at `f221a5ac` (on `be168c67`); `git diff fc9352ec f221a5ac` read
for the fixes only. Exit: **accept**.

- Finding 1 closed: `CoreRefused.toString` prints the case only.
  Mutation (back to `'CoreRefused($failure)'`): "a refusal names its
  case and none of what it carries" and "a refusal that carries a label
  name is kept without it" both fail; restored. The docs
  (`mobile/CLAUDE.md`, `log.md`) now say what the code does. Noticed:
  shell lines that log a refusal (`sync_clock.dart`, `blob_image.dart`)
  lose the failure's fields, a status code among them; the core's own
  lines still carry the status, so a report keeps it.
- Finding 2 closed: on the emulator a share logs 0 "Permission Denial"
  lines (6 before). The sheet looks as before: "Sharing 1 file",
  `keepclone-log.txt` with a plain file icon; this chooser draws no
  thumbnail for a text file.
- Finding 3 closed: after Clear, `run-as … ls -l cache/shared_log` →
  `total 0`, and `app_log.jsonl` is 0 bytes.
- Nit closed: with Off chosen and the app force-stopped and started,
  logcat has the startup line and two core lines, and `app_log.jsonl`
  stays 0 bytes.
- Gates: `cargo test --no-fail-fast` 102 result lines, 1830 passed,
  0 failed, 60 ignored; `fvm flutter test` 2226 passed; codegen twice,
  hash diff 0 lines, `git status` clean.
- Device: debug APK of `f221a5ac`, its x86_64 core packed by `cargo
  ndk`; own stack `keepclone-f154r` on `:8154`, now `down -v`. On the
  first launch the old account's token met the fresh stack, and the log
  kept `WARNING core: Notes sync: the server no longer accepts this
  device: signed out (after 250 passes …)`. A new account was created to
  reach Settings.
- Emulator left: this build, signed in to an account on the `:8154`
  stack, which is gone (reads "could not be reached"); log level
  Information; `:8154` reverse removed, `tcp:8080` reverse in place,
  Wi-Fi on.
- 2026-10-10 lead: review round 2 at f221a5ac, exit accept, 0 findings (noticed: shell lines that log a refusal leave out its details; the core's lines carry the status). The reviewer re-ran the suites, the hash check, its privacy mutation and the share on the emulator. Main moved to 02de26ec (B054, B205): rebase onto that hash and every gate again; a conflict gets the reviewer's look.
- 2026-10-10 executor: rebased onto `02de26ec`, no conflict; new tip `1b1a9d03` (the same change as `f221a5ac`, no edit). Gates at the tip: core fmt and clippy clean; `cargo test --no-fail-fast` 1830 passed, 0 failed, 60 ignored (102 result lines); bindings regenerated twice, md5 diff 0 lines, git status clean; `cargo build -p keepclone-flutter` ok; mobile format 263 files 0 changed, analyze clean, `fvm flutter test` 2237 passed; `cairn arch check` no findings.
- 2026-10-10 lead: rebased onto 02de26ec, no conflict, every gate run again at 1b1a9d03; accepted. The result's Device check matches the reviewer's round 2 log (0 permission denials on share, cache emptied on Clear). The maintainer's own share to a mail app is still open: the emulator has none. Frames under artifacts-fc9352ec/ (no screen changed since) open to veto on V1 to V13.
