# F144 — log

Branch `feat/F144-sync-now-reads-storage-while-full`, cut from `main` at
`24d1efa7`. Tip at the end of execution: `14fc68c8`; after round 2,
rebased onto `5bd312a6`: `9a4ad97a`.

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

## Review round 1 (on 14fc68c8)

A fresh reviewer, read-only, in its own worktree detached at `14fc68c8`.

### Gates, re-run

```yaml
cargo fmt --check:                      clean
cargo clippy --all-targets -D warnings: clean
cargo test --no-fail-fast:              1430 passed, 0 failed, 53 ignored
fvm dart format .:                      0 changed
fvm flutter analyze:                    No issues found
fvm flutter test:                       1651 passed
regeneration (one run on the tip):      0 lines moved; 4 "randomly pick
                                        one" lines, the known four
cairn arch check:                       exit 0
boundaries:                             doc/adr, frontend, api.rs,
                                        server_states.rs, wire.rs: no diff;
                                        push.rs: a doc and one method only;
                                        storage_answered, has_room_since,
                                        room_answered, Refusals untouched
```

### The SD walked

```text
SD  Command::SyncNow, by case (core; engine = keepclone-sync)

 dispatch_now ─ SyncNow ─▶ sync_now(id)
                             account.read_storage_on_next_push()
                               engine.last_storage_read = None   (only this)
                             sync_pass(id)        ── unchanged: in flight?
                                                     Accepted, nothing more
                                                     else stamp last_pass_at,
                                                     record_start(Sync)

 last_storage_read: stamped only by storage_request() (the refusal's
 FullRead, the push's RoomRead, the transfer's 507 StorageRead); read
 only by push()'s floor check. The schedule and the status read nothing
 of it.

 a) full, not in flight: first_step = quarantine, blob deletes, pull —
    always a call before any push — then push(): Full, None -> RoomRead
    -> storage_answered judges: room since baseline -> Ok, send all;
    none -> fold into checkpoints (only when pulled). Never Ok without
    a read that found room (ADR-0028 §3 holds; the push-blind mutation
    below is caught).
 b) not full: push() returns at the state check before the floor; the
    None is inert until a refusal makes it Full, and both ways there
    (push refusal -> FullRead, transfer 507 -> StorageRead) stamp at
    once. Same requests as SyncPass (the test compares the lists).
 c) coalesced, running pass before its push: Accepted, no pass, no
    PassFinished of its own; the running push reads.
 d) coalesced, past its push: the next push reads. Foreground: the
    next due pass, last_pass_at + 5 s (stamped at dispatch). Background:
    the clock is cancelled; the cleared stamp survives cancel_record, so
    the exit flush's push on a full account, or the first pass after the
    return, reads. No wrong answer, one GET.
 e) tap while RoomRead or FullRead is out: the stamp just made is
    forgotten; the answer is judged as before; the next push reads once
    more. At most one extra GET per tap, only while full (plan's Risk).
 f) Foreground: shell_lifecycle untouched (last_pass_at = None only);
    the mutation that forgets there is caught.
 g) SyncNow never reaches the exit flush or Account::sync_pass as a
    call; only through the cleared field, as a new process's None does.
 h) one pass in flight: sync_now adds no second pass; the only state it
    touches is a field both pass kinds already share.
```

The shell: `_work(send)` takes the command; `passNow` =
`_askedFor(core.syncPass)` (the front), `syncNow` =
`_askedFor(core.syncNow)` (the button), one guard, one wait on
`passInFlight` false; a due instant goes `_work(() => _run(due.what))`
and `_run` still sends `SyncPass`. `SyncRunning` wires the presence's
`syncNow` to `_clock.syncNow()`, and `_moved` keeps `_clock.passNow()`.
The button awaits `presence.syncNow()` and stops spinning on the
schedule read (F150's rule holds; "Sync now resolves on the schedule
read that says the pass is over" covers it). Fakes answer `SyncNow` as
`SyncPass`, refusal included.

### Mutations

| mutation | caught by |
| --- | --- |
| drop the forget in `sync_now` | `sync_now_reads_the_storage_and_sends_what_waited_for_room`, `a_tap_joining_a_pass_before_its_push_is_served_by_that_pass` |
| forget on `SyncPass` too | `a_due_pass_inside_the_minute_reads_nothing_and_stays_full`, `coming_back_to_the_front_is_not_a_tap_and_reads_nothing` |
| forget on `Lifecycle(Foreground)` | `coming_back_to_the_front_is_not_a_tap_and_reads_nothing` |
| forget after `sync_pass` instead of before | nothing — an equivalent mutant: a Sync pass's first step always parks on a call (blob deletes or the pull) before any push, and a coalesced tap returns before the order can matter |
| stamp `last_storage_read` in `read_storage_on_next_push` | the tap test and the coalesced test |
| push blind while the stamp is `None` (ADR-0028 §3) | the tap test and the coalesced test |
| the presence's `syncNow` wired to `_clock.passNow()` | `sync_running_test`: a surface's Sync now reaches the core as SyncNow |
| the clock's `syncNow` sends `SyncPass` | `sync_clock_test` (two), `sync_running_test` (one) |
| the return to the front sends `SyncNow` | `sync_running_test`: coming to the front tells the core, and then runs a pass; a pass command still out is not joined by the one coming back |

### Defects

None in behaviour.

### Doc nits

1. `core/crates/keepclone-core/src/application/messages.rs:554` and
   `:945`: two rewrapped doc lines are 105 and 97 columns
   (`Reply::Accepted`, `CoreEvent::PassFinished`); `cargo fmt` does not
   wrap comments. They are copied into the generated Dart, so the fix
   regenerates. (`:963`, 98 columns, predates the task.)
2. `core/crates/keepclone-core/src/application/record.rs` `sync_now`
   doc (and `50-result.md`): "asked for before the in-flight check, so a
   tap that joins a running pass is served ..." — the order is not what
   serves it (the equivalent mutant above). What serves it is that the
   forget belongs to no pass, so a running pass that has not pushed
   reads for it.
3. `messages.rs` `Command::SyncNow` doc (and its Dart copy): "the
   schedule, a lifecycle event and every other caller keep sending
   `SyncPass`" — a lifecycle event sends no `SyncPass` (the shell sends
   one after `Lifecycle(Foreground)`), and "keep sending" narrates
   against a before. Same shape in `application-api.md`: "The schedule
   and Lifecycle keep sending SyncPass".
4. `core/doc/architecture/sync.md`, "When a full account's storage is
   read": "a due pass inside that minute reads nothing and sends
   nothing that adds bytes" — `push()` returns `push_done` there and
   sends nothing at all, checkpoints included.

### Verdict

**accept after fixes**, smallest first: nit 1 (wrap two lines), nit 4
(one phrase), nit 3 (two sentences; regenerate once with nit 1), nit 2
(one doc comment). No code or test change.

### Findings to file

None new. The `pass_in_flight` "only by *Sync now*" wording in
`mobile/doc/architecture/sync.md` is already in the result's follow-ups.

## Round 2 (on 9a4ad97a)

Rebased onto `5bd312a6` (a sha; it adds only editor work in mobile, no
conflict). The four doc nits fixed and folded into the commits they
belong to, so there is one `Closes F144` footer:

```yaml
1096ffb7 (core, with the regenerated Dart):
  messages.rs: Accepted's and PassFinished's docs wrapped to 80 (the
    98-column line at :966 predates the task and is left); SyncNow's
    doc says what sends what, in the present tense
  record.rs: sync_now's doc says the forget belongs to no one pass;
    the order against the in-flight check is not the reason
35ef0148 (mobile): unchanged
9a4ad97a (docs, Closes F144):
  core sync.md: a due pass inside the minute pushes nothing at all
  application-api.md: the same present-tense wording as SyncNow's doc
```

The folding was done without `rebase -i`: temporary fixup commits on
the rebased branch, then a detached HEAD at the first commit with the
core fixup cherry-picked `--no-commit` and amended, the other two
cherry-picked, the docs fixup amended into the last, and the branch
moved there with `git branch -f`. The tree at the end equals the
fixup tip's (empty diff).

Gate on 9a4ad97a, every Rust source touched first: fmt clean, clippy
clean, `cargo test --no-fail-fast` 1430 passed / 0 failed / 53
ignored, `cargo build -p keepclone-flutter` ok, the regeneration twice
with 0 lines moved on each, `dart format` 0 changed, analyze clean,
`flutter test` 1666 passed. tool/measure not re-run (as asked).

## Review round 2 (on 9a4ad97a)

The same reviewer, detached at `9a4ad97a`.

```yaml
behaviour:   14fc68c8..9a4ad97a touches only doc comments and docs in
             core/, nothing in mobile/lib/sync; the round-1 mutation
             table stands. mobile/doc/architecture/editor.md is B042's
gate:        every Rust source touched; fmt clean, clippy clean,
             cargo test --no-fail-fast 1430 passed / 0 failed / 53
             ignored; regeneration 0 lines moved; flutter analyze no
             issues; flutter test 1666 passed
width:       no added line over 80 columns in core/, doc/,
             mobile/lib/sync, mobile/lib/core or the mobile sync doc
nit 1:       Accepted and PassFinished rewrapped; fixed
nit 2:       record.rs sync_now: "belongs to no one pass ... whichever
             push comes next reads"; true, and the order claim is gone
nit 3:       SyncNow's doc and its Dart copy (messages.dart:431-434)
             agree: a shell sends it for the tap alone, a due pass and
             the one after Foreground are SyncPass. Present tense, and
             the [`LifecycleEvent::Foreground`] link resolves in the
             same module. application-api.md says the same
nit 4:       core sync.md: "pushes nothing at all, checkpoints
             included"; matches push()'s push_done
```

**Verdict: accept.**

Rebased onto `97197a79` (T048), no conflict: tip `44dc3fab`; T048's `/server/info` read goes through `limits_request` and neither reads nor stamps `last_storage_read` (only `storage_request` stamps it; only `push()` reads it); gate green — cargo test 1445 passed / 0 failed / 53 ignored, regeneration 0 lines, analyze clean, flutter test 1666 passed.
