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
