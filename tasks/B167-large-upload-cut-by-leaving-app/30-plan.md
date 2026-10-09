# B167 plan

## Open to veto

Prepared under a lead at main `58f8009c`, with no maintainer in the
session. Each row is the default taken; the task follows it unless the
maintainer says otherwise.

| # | Default taken | Why | The alternative |
| --- | --- | --- | --- |
| 1 | **Only the upload already out runs on.** After its answer the pass makes no further call while the app is away; other owed pictures wait for the return | `ADR-0014` §7 says leaving "starts no transfer"; `ADR-0021` says there is no background sync. Letting the call on the wire finish starts nothing; a second upload would. It needs no ADR to change its decision | Go on uploading owed pictures while the process runs, as the old client's timer in effect did. More pictures get up per departure; it revises §7 to "starts uploads" and spends battery and data with the app closed |
| 2 | **A download out at a departure is still let go** | `ADR-0021` r2: inbound freshness is no reason to work in the background. The picture is on the account and nothing is lost | Keep any call out, downloads too. Simpler rule; spends the background on what can wait |
| 3 | **`GoingAway` does what `Background` does to the upload** | If the process ends, the call ends with it and nothing is lost. If it does not (an Android shell may get `detached` and live on), the upload gets its chance. One rule for both | Cancel on `GoingAway` as today. It gains nothing: a dead process cannot answer |
| 4 | **A kept upload whose answer comes while the app is away ends its pass `PassFinished { Cancelled }`**, through the engine's `transfer_cancel`; the step the answer brought is written first | The engine has no "end now" other than the cancel, and a cancel leaves the last transfer's slot as it was, which is the rule for a pass cut short. No message changes, so `messages.rs` (in `F153`'s hands) is not touched | End it as a transfer with an outcome. Needs a new engine end and a new reading of the slot |
| 5 | **A request the pass parked but the binding has not taken yet is let go at a departure**, as today | Taking it after the departure would start an upload while away (row 1). The Flutter binding takes every parked call right after the command that parked it (`actor.rs:389-431`), so this only shows in a test harness or another shell | Keep it too. Starts an upload in the background in a shell that takes calls late |
| 6 | **Lead's decision 2026-10-09, not reviewed: `ADR-0014` §7 is read as still true and not edited**; the proposed sentence and revision entry are kept below the table as a draft for the maintainer, who reads it at the accept. If the executor or the reviewer finds a sentence of `ADR-0014` false under the change, the task comes back to the lead and the question becomes an RFC. `ADR-0021` is not edited either | §7's words stay true: leaving the foreground still starts no transfer and waits for none, and an upload the platform cuts off still goes again at the next launch. What changes is the core's mechanism (the pass is no longer cancelled while its upload call is out), which lives in `attachments.md` and `application-api.md`. `ADR-0021` decides no background sync and best-effort delivery on the way out; a call already out finishing is neither, and its text says nothing of a call in flight | One sentence in §7 and a revision entry (the draft below); a revision entry in `ADR-0021` too |
| 7 | **No shell change.** The Android shell keeps sending `Lifecycle` on `hidden` and `detached` as now | The binding keeps a call while the core names its ticket (`actor.rs:434-464`), so the change is the core's alone. No Dart reads `PassFinished` (`mobile/lib/core/core_sync.dart:13,50`) | A shell-side rule. There is nothing for it to decide |
| 8 | **A device step is required, on the emulator, with the uplink shaped by `tc`** | The host tests cannot show how long Android lets the app run after it is left; that is the Goal's limit. Run A (launcher in front) is pass or fail; run B (another app in front) is a measurement | No device step. The Goal's "goes up across short visits" would then be unshown |

### Row 6's draft, for the maintainer at the accept (not applied)

```text
ADR-0014 §7, after "... goes again at the next launch":
  An upload already on the wire when the app leaves is not cut off by
  the app: it runs on until it is answered or the platform stops the
  process, and nothing is sent after it until the app is back. A
  download on the wire is let go.

Revisions, 2026-10-09 (B167): A departure no longer cancels an upload
  already out. The words above held before and hold now; this says
  which cut the "platform cuts off" is: the platform's, not the app's.
```

## Measured first

**Whether the app should do more than let the upload already out
finish is measured before it is decided:** option A below is what this
task builds; run B of the device step records how long Android let the
app run on and whether the upload completed; the lead files the
follow-up task from that number, with options B and C in its
description. It is not an RFC yet.

This task lifts the cut the app makes; it does not stop the cuts
Android makes. While the app is left, Android may freeze its process
(the cached-apps freezer) or end it, and then the upload restarts from
zero on the next try. Google Keep keeps uploading in the background.

| Option | Gains | Costs |
| --- | --- | --- |
| **A. Nothing more** (this task alone) | No permission, no dependency, no ADR decision changed; restores what the old client meant to do | A picture that needs longer than a visit plus the time Android lets the app run on may still never go up |
| **B. Resumable uploads**: the server keeps the bytes of a cut upload and the next try sends the rest | Every try keeps its progress, on any shell, whatever cut it. Pairs with `B213` (the same for downloads) | A wire change under `ADR-0014`; partial blobs held in Postgres (`ADR-0014` r5) and a rule to clear them; backend and core work |
| **C. A platform upload job** (Android: WorkManager, or a user-initiated data-transfer job) | The only option that finishes after a freeze or a kill, as Keep does. A sealed picture needs only the device token to upload, not the keyring, so `ADR-0021` r4's trade with the biometric lock does not bind it | A new dependency or permission, maybe a notification; reopens `ADR-0021`'s and `ADR-0038`'s "no OS background scheduler" |

Neither B nor C is filed here.

## Noticed

- The old client's 5-second timer kept syncing in the background while
  the process ran (`frontend/lib/sync/domain/sync_scheduler.dart:245,
  314-318`), against its own doc; not brought back here (row 1).

## Analysis

What leaving the app does at `58f8009c`:

```yaml
mobile/lib/sync/sync_clock.dart:40-43: resumed -> Foreground,
  hidden -> Background, detached -> GoingAway
mobile/lib/sync/sync_running.dart:129-143 _moved: stops the clock for a
  departure, then sends Lifecycle; nothing else
core application/sync.rs:316-345 shell_lifecycle:
  Foreground: lifecycle = Foreground, both passes due at once, restate
  Background: lifecycle = Background (GoingAway leaves it)
  both: cancel_transfer(), cancel_record(), then the exit flush, awaited
    in the command; the cancels' PassFinished come last
core application/transfer.rs:
  30-47 InFlight { command_id, ticket, request: Option, uploading }
  73-84 transfer_arrived: takes InFlight, steps the engine, after_step
  98-107 cancel_transfer: forgets InFlight, engine.transfer_cancel(),
    PassFinished { Cancelled }
  116-145 after_step: parks the next call, or ends the pass
  147-154 park_transfer: a new InFlight, uploading = Carries::Upload
  216-221 take_transfer_call: the request, once
core application/calls.rs:238-262: calls_in_flight names the
  transfer's ticket; arrived routes an answer by ticket, and one nobody
  waits on writes nothing
core application/session.rs:540-560 closing: a sign-out and the
  server's drop call cancel_transfer, then cancel_record
core application/sync.rs:261-296 schedule_over: no transfer is named
  while one is in flight; nothing at all while not Foreground
core/bindings/flutter/src/actor.rs:434-464 follow_the_calls: runs after
  every dispatch and arrival; spawns each call the session left, aborts
  each whose ticket calls_in_flight no longer names
keepclone-sync transfer.rs:353-355 transfer_cancel: forgets the plan
```

So a departure drops the upload twice: the core forgets the pass, and
the binding aborts the request because its ticket is no longer named.
Keeping the ticket named is enough for the binding to keep the call.

The old client: the call ran on, because nothing cancelled it on
`hidden` (`10-description.md`, Decided). Its timer also went on
starting passes in the background; this task does not bring that back
(row 1).

What Android does to a left app is not measured here. From AOSP's
rules, not checked on a device: an app left for the launcher is the
"previous app" and is not frozen; one pushed further back by another
app becomes cached and may be frozen by the cached-apps freezer. A
frozen process sends nothing more; the kernel still sends what is in
the socket's buffer. The tokio bounds count the frozen time, so a call
past its bound at the thaw ends unreachable at once.

Tests that leave the app with an upload out
(`tests/application_transfer.rs`): `leaving_cancels_the_transfer` and
its two `#[test]`s (396-441), `a_cancelled_transfer_leaves_the_last_attempt_as_it_was`
(443-460, `GoingAway`), `a_cancelled_passs_late_answer_is_not_taken_for_the_next_passs`
(464-500, `Background`). The other files that send a departure
(`application_sync.rs`, `application_record.rs`, `application_view.rs`,
`application_delete_race.rs`) have no transfer out. `tests/session.rs:919`
`a_sign_out_while_a_picture_goes_up_cancels_the_pass` pins the
sign-out.

## Implementation Strategy

A departure treats the transfer in flight by what its call carries:

```text
SC  the transfer pass in flight, at a departure

  call out is an upload, request taken ──Background/GoingAway──▶ kept
  call out is a download, or request
    not taken yet ───────────────────── Background/GoingAway ──▶ cancelled
                                                                 (today)
  kept ──answer, app still away──▶ step written; any next call dropped;
                                   transfer_cancel; PassFinished
                                   { Cancelled }
  kept ──Foreground──▶ in flight as before: the answer steps the pass
                       and it goes on
  kept ──sign-out / server's drop──▶ cancelled (session.rs, unchanged)
```

- `InFlight` carries whether a departure has happened while its call
  was out. `shell_lifecycle` calls a transfer rule of its own for a
  departure in place of `cancel_transfer`; `Foreground` clears the mark
  before it returns. The record pass is cancelled as now.
- When a marked pass's answer comes, the step the engine returns is
  written and raised as any step's is. If the step ended the pass, it
  ends as it says. If it asks for another call, the call is dropped,
  `account.transfer_cancel()` forgets the plan, and the pass ends
  `PassFinished { Cancelled }` (row 4). The mark has to be read before
  `park_transfer` makes a fresh `InFlight`.
- Nothing else moves: the ticket stays the one the pass waits on, so
  `calls_in_flight` names it and the binding keeps the call.

Rejected on the way:

- **Waiting for the upload inside the lifecycle command.** `ADR-0014`
  §7: "waits for none". The command must end fast; the flush is what it
  waits for.
- **Keeping the pass and letting it go on after the answer.** Row 1.
- **A shell-side rule** (not sending `Background` while an upload is
  out). The core owns what a departure does (`ADR-0038`); the shell
  does not know a call is out.

## Claims the tests must prove

The executor picks the mutation for each. K1-K3 are red at the base;
K4-K6 pin what does not change and are green before and after.

```yaml
K1: an upload out when the app goes to the background, and when it
  goes away, is not cancelled. The lifecycle command raises no
  PassFinished for the transfer, the flush still sends the notes, the
  call's ticket is still waited on, and its answer, arriving after,
  confirms the picture. That address reaches the server once across
  the departure and the next pass
K2: while the app is away, a kept upload's answer ends its pass with no
  further call; a second owed picture stays owed, and goes up on a pass
  after the return
K3: coming back before the kept upload's answer lets the pass go on:
  after the answer it takes its next call (the second picture's upload)
  and ends as a transfer that uploaded both. No second transfer pass is
  started meanwhile
K4: a download out at a departure is still cancelled, and its late
  answer stores nothing
K5: an upload the pass parked and the shell has not taken yet is let go
  at a departure; no call is left to take
K6: a sign-out after the app was left still cancels a kept upload; its
  answer writes nothing (tests/session.rs)
kept claims: the three tests listed in Analysis keep what they prove,
  with a cancel that still cancels (a download out, or a sign-out) in
  place of an upload left behind: a cancelled pass's late answer is not
  taken for the next pass's call; a cancelled transfer leaves the last
  attempt as it was; what a cancelled pass's steps committed stays
```

## Files to Modify

```yaml
core/crates/keepclone-core/src/application/transfer.rs:
  InFlight's mark; the departure rule; the end at the answer while
  marked (transfer_arrived / after_step); the module doc's last
  paragraph; cancel_transfer's doc if it names a departure
core/crates/keepclone-core/src/application/sync.rs:
  shell_lifecycle: the departure rule in place of cancel_transfer;
  Foreground clears the mark; the comment at 333-338
core/crates/keepclone-core/tests/application_transfer.rs:
  K1-K5; the three tests in Analysis rewritten; the module doc ("a
  cancel on the way to the background")
core/crates/keepclone-core/tests/session.rs: K6
core/doc/architecture/attachments.md:
  the trap "One transfer pass is in flight, and a cancelled one's
  answer is dropped by ticket" (about :544-553: what a cancel is); the
  paragraph at :555-559 replaced by a heading stating "Leaving the app
  lets an upload already out run on, and starts nothing after it", a
  trap block binding application/transfer.rs and application/sync.rs,
  and what Android may still do to it (row 8's measurement)
core/doc/architecture/application-api.md:
  "Lifecycle is a command, not a port" (about :1317-1329: "Both cancel
  a record pass and a transfer pass in flight"); the slot table's
  "cancelled" row (about :1400-1405)
```

No other file. Nothing under `core/bindings`, `mobile/`, `backend/`,
`keepclone-sync`, `keepclone-storage`; no `messages.rs`, no
`Cargo.toml`, no migration. No file under `doc/adr/` is edited (row
6), and `mobile/doc/architecture/sync.md` is not either ("Going behind and
going away both cancel" there is the shell's timer, which stays true).
The dated design note `doc/design-notes/2026-09-26-sync-off-the-command-path.md`
is not edited.

## Task Checklist

1. Rebase onto main once `F153` has landed (and `B166`, if it has);
   check the assumptions below; log any that broke.
2. K1-K3 and K5 written, and red at the base for K1-K3.
3. The mark, the departure rule and the end at the answer
   (`transfer.rs`, `sync.rs`); K1-K3 green.
4. The three tests in Analysis rewritten to keep their claims; K4-K6.
5. Docs: `attachments.md`, `application-api.md`. Grep `core/doc`,
   `doc/` and `mobile/doc` for any other sentence saying a departure
   cancels an upload or a transfer; one in `ADR-0014` (or any ADR) that
   the change makes false stops the task and goes to the lead (row 6).
6. The core gate.
7. The device step; its findings into `attachments.md`'s new paragraph
   (what run B measured, on which image) and into the result.
8. `50-result.md`, including why `ADR-0014` and `ADR-0021` are
   unchanged, and the line "Run B:" filled as the Definition of done
   says.

## Boundaries

- **The record pass is cancelled at a departure exactly as now**
  (`cancel_record`, `application_record.rs:841-1067`). Only the
  transfer changes.
- **The exit flush is unchanged**, still awaited inside the lifecycle
  command, and its events keep their order (`application-api.md`, "A
  lifecycle flush raises ..."). The kept upload adds no event to the
  lifecycle command.
- **`Session::closing` is not touched.** A sign-out and the server's
  drop cancel every pass, a kept upload included.
- **The ticket guard stays as it is** (`calls.rs:238-262`): an answer
  whose ticket nothing waits on writes nothing.
- **No new `Command`, `Reply` or `CoreEvent`, and no field on one.**
  `messages.rs` is `F153`'s in flight.
- **`RequestBounds` and the transfer budget are not touched.** An
  upload's bounds are `B164`'s, done, and `B211`'s; the 30 s budget is
  read after each call as now.
- **The binding is not touched.** If a test shows `follow_the_calls`
  aborting a kept call, that is a finding to stop on, not to patch in
  `actor.rs`.
- **No test asserts the status's offline flag after a kept upload that
  ended unreachable.** How a cut upload reads is `B211`'s.
- **Nothing in the shell.** No permission, no service, no dependency.

## Definition of done

Product checks, from `core/` (`doc/toolbox.md`):

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test --no-fail-fast
```

No mobile gate: nothing under `mobile/` changes. The device step needs
the core cross-built and the APK installed by their `doc/toolbox.md`
rows ("cargo ndk", the APK build and install).

**The device step** (emulator, a backend of the executor's own, not the
shared `:8080`; the uplink shaped with `tc` under `adb root` on the
interface `adb shell ip route get 10.0.2.2` names, which is `wlan0`
while Wi-Fi is on, not `eth0`: `D048` found shaping `eth0` does
nothing there, so `doc/toolbox.md`'s "Driving the emulator by hand" is
read with that correction until `D048` lands).
Shape it above the 16 KiB/s upload floor, e.g. 320 kbit/s; a 4 MB
picture then needs about 100 s against a bound of about 245 s
(arithmetic, `ports.rs` `headers_for`). Attach it, and about 20 s into
the upload:

- **Run A:** press Home and stay on the launcher for about 3 minutes,
  then come back. Claim: the picture was stored on the account before
  the return, and its address was uploaded once.
- **Run B:** press Home, open another app (Settings) and stay there
  about 3 minutes, then come back. Record, without a pass or fail,
  whether the upload finished while away, whether and when the process
  was frozen, and what happened at the return. Name the system image.
  **`50-result.md` carries this as a line the executor must fill:**
  `Run B: <system image>; the app ran on <seconds> after Settings came
  to the front (frozen at <time> / not frozen / ended); the upload
  <completed while away / failed at the return / restarted whole>.`
  It is the number the follow-up task is filed from ("Measured
  first").

Assumptions about the tree, to check after the rebase:

- `cancel_transfer` is called only from `shell_lifecycle`
  (`sync.rs:339`) and `Session::closing` (`session.rs:550`).
- `InFlight::uploading` is true exactly when the call out is a blob
  `PUT` (`park_transfer`, `Carries::Upload`).
- `follow_the_calls` runs after every dispatch and every arrival, and
  aborts only calls whose ticket `calls_in_flight` does not name.
- The only tests leaving the app with a transfer out are the three in
  Analysis.
- `F153` adds no test that leaves the app with an upload out (none on
  its branch at the time of preparation).
- No doc other than `attachments.md` (:544-559) and
  `application-api.md` (:1317-1329, :1400-1405) says a departure
  cancels an upload.

## Risks

- **Android may freeze the app soon after it is left**, and then this
  task changes little on that phone. Shown by run B. It is the
  question under "Measured first", not this task's to fix.
- **A frozen upload may fail at the thaw.** The tokio bound counts the
  frozen time, and the server may have closed the connection (Tomcat's
  default read timeout; `backend/src/main/resources/application.yml`
  sets none; not measured). The call then ends unreachable, the status
  may read offline until the next transfer (`B211`), and the picture
  goes whole next time: today's outcome, no worse.
- **A kept pass's `PassFinished` now comes from an arrival, not from the
  lifecycle command.** No shell reads it today; a web shell (`F099`)
  must not wait for it at a departure. `application-api.md` says so.
- **A second `Background` while an upload is kept** (a `hidden` after a
  `detached`) must leave it kept. K1's two cases cover each alone; the
  executor checks the rule is idempotent.

## Shared with tasks in flight

| Task | State | Files shared | What B167 assumes | If the order is swapped |
| --- | --- | --- | --- | --- |
| `F153` | in progress (agent3) | `tests/application_transfer.rs`, `attachments.md`, `application-api.md` (other sections) | Lands first; B167 rebases onto its landing hash before step 2. It adds no departure test and does not touch the cancel paragraph | `F153` rebases onto B167: textual conflicts only, in the test file and the docs; nothing in it relies on the cancel at a departure |
| `B166` | ready | `attachments.md` (the download paragraph and the stall trap) | Either order. If it lands first, rebase before step 5 | It rebases its doc edits; its download bounds do not touch what a departure does |
| `B165` | backlog, held by RFC010 | `tests/application_transfer.rs`, `attachments.md` (it may edit the leave-the-app paragraph "if it stops being true") | Lands after B167, so it reads the new paragraph. B167's end at the answer is in the application and holds whatever the engine's next call is, so B165's "a failed upload ends the uploads, not the pass" does not change it | B167 rebases, rewrites that paragraph whatever B165 left in it, and keeps the rule |
| `B211` | filed, no milestone | `application/sync.rs` (`is_offline`, `record_transfer`; B167 edits `shell_lifecycle` only), `attachments.md` (the upload answers) | Lands after B167 | B167 rebases; the Boundaries already keep its tests off the offline flag |
| `B213` | filed, no milestone | `attachments.md` only | Either order | A download let go at a departure keeps whatever B213 keeps of a cut download; nothing here changes |

Also on this code: `B179` (v2.1, backlog) would cancel an upload whose
picture was removed; that cancel must apply to a kept upload too, and
B167's mark does not stand in its way. `B209` (ready) edits
`pulled`'s doc in `application/sync.rs`, next to `shell_lifecycle`: a
rebase, no shared rule.
