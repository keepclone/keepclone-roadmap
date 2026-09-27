# F144 — log

Branch `feat/F144-sync-now-reads-storage-while-full`, cut from `main` at
`24d1efa7`. Tip at the end of execution: `14fc68c8`.

## Baseline (before the first edit)

```yaml
cargo fmt --check:      clean
cargo test --no-fail-fast: 1425 passed, 0 failed, 53 ignored (88 suites)
fvm flutter test:       1645 passed
cairn arch check:       exit 0, 10 "unused" notices (unchanged at the end)
clippy / analyze:       not re-run before the first edit; main was clean
                        at 24d1efa7 and both are clean at the tip
```

## What happened

- The acceptance tests went into a new file,
  `core/crates/keepclone-core/tests/application_full.rs`, beside
  `application_sync.rs` (the plan allowed either). Red was shown twice:
  first by compilation (no `Command::SyncNow`), then with the variant in
  and the forget removed from `sync_now` — the tap test and the
  coalesced test failed on the storage-read count (1, not 2), the other
  three passed. Restored; the file ran 20 times green.
- A sixth test drafted beside them (the floor holds for a due pass after
  a tap read) was dropped: re-zeroing the limit makes the fold's
  checkpoint be refused `account_full`, whose own baseline read moves
  the count, so it tested the refusal rather than the floor.
  `server_states.rs` already holds the floor.
- The shell's clock: `_work` now takes the command to send rather than
  a `DueWork`, so `passNow` (SyncPass) and `syncNow` (SyncNow) share one
  body, `_askedFor`; a due instant still goes through `_run`.
- Regeneration: first run wrote `frb_generated.rs`, `frb_generated.dart`,
  `messages.dart` and `messages.freezed.dart`; the name-collision log
  showed the known four same-item keys. After committing, the second run
  changed nothing (`git status --porcelain core/bindings/flutter
  mobile/packages` = 0 lines; `.fvmrc` untouched).
- Mobile fakes: every `SyncPresence(passNow: ...)` in the tests became
  `syncNow:`; the fakes answer `SyncNow` as they answer `SyncPass`,
  refusal included.

## The walk (deviations from the plan's recipe)

- Built as the lead asked, not as the plan's Definition of done says:
  a **debug** APK for **x86_64 only** (`cargo ndk -t x86_64`, then
  `flutter build apk --debug --target-platform android-x64`) — the
  emulator is x86_64 and the lead's instructions named that build.
- Own stack `keepclone-f144` on 8144 (the plan's `-p f144` spelled as the
  lead's project name); the measure root ran against it too, never 8080.
- **Step 2 needs an edit to a note whose stored history is a single
  checkpoint.** The first control edit went to a note whose history was
  checkpoint + delta: the device sealed a checkpoint whose compaction
  freed what it added, the server stored it on a zero limit, and the
  account never went full. Editing the other note (one checkpoint) made
  a delta, which was refused. The plan's Risks named compaction; this is
  the concrete shape of it.
- Restoring the emulator: the dcb097b debug APK hit an ANR twice on the
  connect screen, on the first key event after focusing the address
  field (main thread running in `libapp`, host load average ~14). Waiting
  ~15 s after focusing before typing got through. Both APKs also dropped
  the first typed character when text was sent right after the tap.
