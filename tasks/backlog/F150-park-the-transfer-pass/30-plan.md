# F150 plan: park the transfer pass at the network

Prepared at `2b5d1bd` (main), reading B144's branch tip `cad49e1`
(`fix/B144-bound-a-sync-pass-hold`, at review) for `transfer.rs`,
`http.rs`, `http/native.rs` and `ports.rs`. **Execution starts from
main once B144 has merged**; every line reference below to those four
files is to B144's version.

## Decisions

### D1 How the borrow is kept off each await (recommended; the maintainer confirms)

The fork the design note and ADR-0038 ("Not settled here") left open.
Both shapes need the same split of the engine's code, and that is the
finding that decides it: today every step of the transfer is a
`&mut self` async method that runs a transaction, awaits
`self.http.send(..)` and runs the next transaction
(`transfer.rs` `upload_owed` -> `upload` -> `blob_exchange` ->
`http.rs` `send`). Whichever shape is chosen, "the request" and "what
its answer does" have to become two synchronous halves with the await
between them. What differs is where the loop's state lives and who
holds the session while the call is out.

```text
SD  (2) the transfer as steps: a keystroke while a download is parked

 shell          actor (inbox)             Session > .. > engine        call task       server
  | Transfer --->| dispatch --------------->| free + walk (1 tx);        |               |
  |              |                          | plan; GET x                |               |
  |<-- Accepted -|<-- Accepted, Park(call) -|                            |               |
  |              | spawn_local(call) ----------------------------------->| GET x ------->|
  | Edit 'a' --->| dispatch --------------->| merge_edit (1 tx)          |               |
  |<-- Edited ---|<-------------------------|                            |               |
  |              |                          |                            |<---- bytes ---|
  |              |<-- Arrived { ticket, answer }: an envelope, posted ---|               |
  |              | resume ----------------->| store bytes (1 tx); next   |               |
  |              |                          | call, or the end           |               |
  |<- events, PassFinished                  |                            |               |

  the call owns a clone of the Http port and its Request: 'static,
  nothing of the session in it. A borrow across an await cannot compile.
```

```text
SD  (1) the borrow dropped at each await: the same keystroke

 shell          actor (select!)           Rc<RefCell<Session>>         pass future      server
  | Transfer --->| borrow_mut: start ------>| free (1 tx); release       |               |
  |<-- Accepted -|                          |                            | GET x ------->|
  | Edit 'a' --->| borrow_mut: dispatch --->| merge_edit (1 tx)          | (not polled   |
  |<-- Edited ---|  the RefMut is held across the dispatch's own awaits  |  meanwhile)   |
  |              | select: poll the pass ------------------------------->|<---- bytes ---|
  |              |                          |<- borrow_mut: store (1 tx) |               |
  |<- events, PassFinished                  |                            |               |

  hazard: a RefMut kept across `GET x`, or the pass polled while a
  command's dispatch awaits = "already borrowed", a panic on the actor
```

```yaml
2_steps (recommended):
  person:   identical to (1) on the phone; in the browser the same shape
            works on the worker's event loop, where (1) does not
  reader:   the transfer reads as a plan and two halves per call, the
            await visible in exactly one place (the call), and the
            engine's async transfer_pass stays as a ten-line driver
            over the same steps, so the sync crate's suite is untouched
  checked:  by the compiler: the call is 'static and owns no borrow; the
            session stays a plain &mut owned by the loop
  cost:     transfer.rs's three loops become an explicit plan (a queue
            and what is out); http.rs and push.rs's read_storage split
            into request and answer; a resume path through Session,
            Application and Account
1_shared_cell (the report's first choice; the alternative):
  person:   identical on the phone
  reader:   the loop stays a loop in an async fn; but every access is
            cell.borrow_mut().<four layers down>, and the actor's own
            dispatch holds the RefMut across every command's awaits
            (a SyncPass, a secure-store read), which needs an
            allow(clippy::await_holding_refcell_ref) at the heart of the
            loop, where the lint would otherwise be the check
  checked:  at run time, and only by the rule "the pass is polled from
            the loop's select, never spawned": a spawned pass is polled
            while a command awaits and panics. The browser worker polls
            every spawned future from its event loop and cannot keep
            that rule, so (1) would have to be re-done there (F099)
  cost:     the same engine split (the Http future borrows the engine,
            so it has to be cloned out from under the borrow either way)
            plus a RefCell on the session
```

**Recommendation: (2).** It reverses the design report's first choice,
which assumed (1) was the small one; the code shows (1) needs the same
split plus a cell, and keeps the one check the compiler could make
unmade. Because ADR-0038 carries preference claims (r1, r6), its "Not
settled here" paragraph is the maintainer's to settle
(`doc/adr/00-RULES.md`, "What an agent may change"): the plan is
written on (2), and (1) would change steps 6-8 only (the split in
steps 1-2 is common).

### D2 The answer comes back as an envelope, not through a select!

The call's future is spawned on the actor thread (`tokio::task::LocalSet`
and `spawn_local`, with the runtime `current_thread` as now) and, when
it completes, posts `Envelope::Arrived` into the same inbox. The inbox
becomes a `tokio::sync::mpsc` unbounded channel (`send` is synchronous,
so frb's pool threads post as they do now). Every await on the actor
(`recv`, a command's dispatch) runs under the LocalSet, so the call
makes progress during a held `SyncPass` too; its answer is served in
arrival order behind the commands already queued. This is the worker's
mailbox shape (`doc/design-notes/2026-09-20-the-same-slice-through-a-worker.md`,
answer 3: the worker is the thread, the mailbox the queue,
`spawn_local` the executor), so F099's phase 3 is the same design on
wasm-bindgen-futures. Alternative, one line: `select!` over the inbox
and the pending call; it works on the phone and has no counterpart on
the worker.

### D3 The messages (a vocabulary change: lands alone, bindings regenerated)

```yaml
Reply::Accepted:                 new, no fields. TransferPass's only
                                 answer, a coalesced one included
Reply::TransferFinished:         removed; nothing answers it
CoreEvent::PassFinished:         new: { command_id: u32, ended: PassEnded }
                                 raised last, after the pass's status,
                                 exactly once per accepted pass
PassEnded (new enum, unique bare name, checked):
  Transfer { transfer: Transfer }  what TransferFinished carried
  Refused { failure: Failure }     what Refused carried
  Cancelled                        Background, GoingAway, sign-out
                                   (F151 adds Record { outcome })
Reply::PassFinished { outcome }: unchanged; SyncPass and the lifecycle
                                 flush still answer it (F151's)
Schedule.next_transfer_at:       absent while a transfer is in flight;
                                 the doc comment says so
Command::TransferPass:           unchanged
```

The shell resolves on the schedule read, not on the event: the clock
already re-arms on every `StatusChanged`, and the end of a pass moves
the schedule. The shell change is small and is this task's (step 10),
not a task of its own: `core_sync.dart`'s `transferPass()`
reads `Accepted`, and the clock's `_work` then runs its status read and
re-arm as it does now, so the one guard is free at once. "Sync now" is
a record pass and does not change until F151, which reuses the
schedule's absence (or adds a status field) for the record pass; the
event's `ended` is there for tests and for F151, and no shell stores it.

### D4 The budget (open to veto)

`TRANSFER_BUDGET_MILLIS` stays time on the engine's clock from the
pass's start, checked after each call (every pass makes at least one),
and grows from 2 s to **30 s**. Its reason changes and the doc says
the new one: a parked pass holds no command with its length, but it
holds the one-transfer guard, and a picture attached during a long
download backlog (a first sync) is the only copy there is and goes up
only in the next pass, which starts with the uploads. 30 s bounds that
wait and the staleness of the pass's plan (the free's walk, the queue
order), and one pass per 30 s is also one walk of every closed note per
30 s instead of per picture. Held time is not a budget: each step
holds for milliseconds and it would never trip. Alternative, one line:
a byte count per pass, which is blind to the link's speed, the reason
B144 rejected it.

### D5 The upload bound grows with its bytes (open to veto)

`RequestBounds` gains a floor rate, and an upload's headers phase is
`max(picture, body length / slowest_upload)` with
`slowest_upload = 16 KiB/s` (10 MiB -> about 11 min). The fixed
`picture` stays the floor for small pictures. The rule lives in
`ports.rs` beside the fixed figures, so the browser's adapter reads
the same one. Downloads keep the fixed body bound: a slow link that
cannot bring a large picture down inside 2 minutes is a finding, not
this task (its stall put-off would have to grow with it).
Alternative, one line: a no-progress bound (nothing accepted by the
socket for N s), which also ends a dead pooled connection in N s rather
than in the grown bound, but needs reqwest's `stream` feature and a
body wrapper.

### D6 The rest, as defaults (each open to veto)

```yaml
coalesce:     a TransferPass while one is in flight answers Accepted,
              stamps nothing, sends nothing, raises no PassFinished;
              the schedule asks again after the running one ends.
              Alt: queue one re-run after it
nothing_to_do: a pass that ends in its first step still answers
              Accepted, its PassFinished already raised before the
              reply (events before the answer, as every command)
cancel:       Background and GoingAway cancel before their flush;
              sign-out's cancel is the application being dropped. The
              call is aborted (dropping it drops the request: an upload
              goes whole again later), the ticket moves on, an Arrived
              with an old ticket is ignored, PassEnded::Cancelled is
              raised, and the transfer's ending slot is left as it was
              (a cancel is neither a success nor a failure)
events:       per step, in the fixed order (views, open notes,
              arrivals, status), so a tile flips as its picture lands:
              AttachmentsArrived becomes one per step that landed
              bytes. Alt: collect them and raise at the end, as today
activity:     Uploading while an upload is out (ADR-0032 §4: before a
              non-empty batch goes out, held while it is), latched for
              the floor when it returns; Downloading when a picture
              lands. The application-api trap narrows to the record
              pass; F151 deletes it. Alt: activity after the pass
record_pass:  a SyncPass (still held here) dispatched while a transfer
              is parked runs to its end and answers; the transfer's
              answer waits in the inbox. A 401 or 426 at a transfer
              step is recorded in that step's transaction as today
signed_out:   a transfer step that ends SignedOut does at resume what
              `Session::delegate` does after a reply (says_signed_out):
              the token entry goes and the phase moves
stall_wait:   unchanged (see the description)
```

### D7 What "one transaction" means for each step

```yaml
first step (in the dispatch): stopped() read; the free and its walk
       (one tx, as now: the trap "The free reads the notes inside the
       transaction that forgets the rows" stands); pending rows and
       account_state reads; the first request built
upload: bytes_of read -> PUT out -> on the answer, one tx each:
       confirm | mark_too_large | remember_deleted, or a 507's cursor
       write (read-modify-write in its tx) followed by the storage GET
       out -> read_storage's cursor write (it re-reads the cursor in
       its tx, push.rs)
download: owes_download's reads -> GET out -> store_downloaded |
       remember_deleted (one tx); wait_longer, put_off_stalled and
       refused_blobs are engine memory, written in the step
bookkeeping: transfer_moved, the budget check, last_transfer_at, the
       ending slot and the activity are memory, written in the step
the claim: no write after a call stands on a read made before it;
       each re-reads what it changes inside its own transaction
```

## Analysis

- `core/bindings/flutter/src/actor.rs` `serve` (2b5d1bd:224-258):
  `inbox.recv()` (std mpsc), then `runtime.block_on(session.dispatch(..))`,
  events pushed before the reply. `Envelope` has `Dispatch` and
  `Resubscribe`. The runtime is `current_thread` with `enable_all`.
  `bindings/flutter/Cargo.toml` has tokio `net`, `time`; the workspace
  adds `macros`, `rt`. `sync` is needed for the channel.
- `Session::dispatch` (application/session.rs:113) routes to
  `Application::dispatch` (application.rs:146), where `TransferPass`
  is `self.transfer().await` (application/sync.rs:369-395):
  `undelivered` before, `account.transfer_pass().await`, `delivery_moved`,
  `record_transfer`, `report(activity_of(..))`, `transferred(..)`
  events, `Reply::TransferFinished`. `delegate` (session.rs:370) checks
  `says_signed_out` on the reply, `TransferFinished { SignedOut }`
  among its arms (session.rs:464-478).
- `Account::transfer_pass` (account/attachments.rs:209-217) awaits the
  engine and marks the open notes naming uploaded or refused addresses.
- The engine (B144's transfer.rs): `transfer_pass` -> `transfer_steps`
  (the free with the walk, `upload_owed`, `download_missing`), the
  budget checked after each call; `upload` and `fetch_blob` each await
  `blob_exchange` (http.rs) between transactions; `record_account_full`
  awaits `read_storage` (push.rs:241); `download_blob` (AttachmentBytes,
  held until F151) shares `fetch_blob`.
- `Http::send(&self, ..) -> impl Future` (ports.rs): under edition 2024
  the future captures `&self`, so a 'static call needs a clone of the
  port moved into it (`NativeHttp` and the test `FakeServer` are
  `Clone`; `Session` already bounds `H: Http + Clone`).
- The shell: `SyncClock._run(DueWork.transfer)` awaits
  `core.transferPass()` (sync_clock.dart:231-236), which matches
  `Reply_TransferFinished` (core_sync.dart:19-24); nothing reads the
  `Transfer` it returns. `SyncRunning._followed` re-reads the status and
  re-arms on every `StatusChanged` (sync_running.dart:88-97).
- Interleaving that is new: until now a transfer never had a command
  or a record pass between two of its steps. Each is safe on the rows
  (D7), and the blob tables converge: a delete owed is its own table
  (`blob_deletes`), `confirm` does not touch it, a PUT after the DELETE
  is answered 410 (`remember_deleted`), bytes stored for a note that
  left are freed by the next free. The attachments page's sentence
  "nothing between them writes a note" becomes false and is re-argued:
  a plan one free old costs at worst one call per address.

## Implementation Strategy

Engine first, driven exactly as today by its own async driver, so the
sync crate's suite proves the split before anything parks; then the
session's parked path over the same steps; then the actor; then the
shell and the pages. Rejected on the way: (1) (D1); a select! loop
(D2); a status field for "in flight" (the schedule already says when
the core wants a transfer, and moves at its end); keeping
`TransferFinished` beside `Accepted` (two answers to one command).

## Files to Modify

```yaml
core/crates/keepclone-sync/src/transfer.rs:  the plan (queue and what is
  out) on the engine; transfer_start / transfer_answer returning the
  next Request or the end; transfer_pass kept as the driver over them;
  fetch_blob and upload split into request and answer; the budget's
  figure and doc
core/crates/keepclone-sync/src/http.rs:      send / blob_exchange / exchange
  split so a step classifies an answer that arrived outside it
core/crates/keepclone-sync/src/push.rs:      read_storage split the same way
  (the record pass keeps its async wrapper)
core/crates/keepclone-sync/src/engine.rs:    the plan field; with_policy
core/crates/keepclone-sync/src/ports.rs:     RequestBounds' floor rate and
  the headers bound that grows with the body
core/crates/keepclone-sync/src/http/native.rs: reads the grown bound
core/crates/keepclone-sync/src/lib.rs:       exports
core/crates/keepclone-sync/tests/request_bounds.rs: the growing bound
core/crates/keepclone-core/src/account/attachments.rs: the step API per
  call, marking open notes per step; transfer_pass kept as the driver
core/crates/keepclone-core/src/application/sync.rs: start, resume,
  coalesce, cancel, per-step events and activity, the ending slot,
  schedule absent while in flight
core/crates/keepclone-core/src/application/status.rs: activity while an
  upload is out
core/crates/keepclone-core/src/application.rs: TransferPass and
  Lifecycle routing; the parked call and its ticket
core/crates/keepclone-core/src/application/session.rs: resume routing,
  the signed-out check at resume, sign-out dropping the call
core/crates/keepclone-core/src/application/messages.rs: D3
core/crates/keepclone-core/tests/*.rs:       TransferFinished -> Accepted
  and a driver to PassFinished (application_sync, application_editor,
  application_copies, session, keystroke_over_a_session); the new held,
  coalesce, cancel, interleave and signed-out tests; live_attachments
core/bindings/flutter/src/actor.rs, Cargo.toml: D2, the actor test
core/bindings/flutter/src/frb_generated.rs, mobile/packages/keepclone_core/lib/src/rust/**:
  regenerated, not edited
mobile/lib/core/core_sync.dart:              transferPass reads Accepted
mobile/lib/sync/sync_clock.dart:             doc comment only, unless a
  test shows the guard needs more
mobile/test/sync/sync_clock_test.dart, and every fake answering
  Reply.transferFinished
docs: core/doc/architecture/application-api.md, attachments.md, sync.md,
  bindings.md; mobile/doc/architecture/sync.md; doc/adr/0038 (built_note;
  "Not settled here" once the maintainer settles D1); doc/toolbox.md if
  a measured row's output changes; core/doc/slices if a file is added
```

## Task Checklist

Phase A, the sync crate (no message change):

1. Split `http.rs`'s `send`/`blob_exchange`/`exchange` and push.rs's
   `read_storage` into building the request and classifying an answer
   that arrived outside; the async forms stay as wrappers.
2. Rewrite the transfer's three loops as a plan on the engine and two
   step functions (start; answer), each step its own transactions per
   D7; `transfer_pass` becomes the driver over them and
   `download_blob` keeps its async form over the shared halves.
3. The budget: 30 s and its new reason (D4).
4. The growing upload bound in `ports.rs` and `native.rs` (D5), with
   its `request_bounds.rs` test.
   Gate: the core's three lines; `tests/attachments.rs` unedited and
   green. Hand-off entry in `40-log.md`.

Phase B, the facade and the actor (lands alone: D3 regenerates):

5. `messages.rs`: D3.
6. The account's and application's step path: start in the dispatch,
   resume by ticket, per-step events and activity, coalesce, the
   schedule absent while in flight, cancel on Background/GoingAway
   before the flush, the ending slot, `PassFinished` last.
7. The session: resume routing, the signed-out check at resume,
   sign-out dropping the call and a late answer writing nothing.
8. The actor: async inbox, LocalSet, `Envelope::Arrived`, abort of the
   held call on a cancel, the stale ticket ignored.
9. Tests (below); regenerate the bindings; the core's gates.
   Hand-off entry in `40-log.md`.

Phase C, the shell, the pages, the proof:

10. `core_sync.dart` and every fake answering `transferFinished`; the
    clock test (D3).
11. The pages and records (below).
12. `live_attachments` against a backend of one's own, both paths.
13. The measurement (below); `50-result.md`.

### What the tests have to prove (claims, not recipes)

```yaml
actor, load-bearing: an Edit sent through the actor while a transfer's
  download response is held is answered before the response is
  released, and PassFinished reaches the sink after it. Red at 2b5d1bd
session, held, each await: an upload, a download, the storage read
  after a 507 - an Edit dispatched while each is out is answered, and
  the pass ends with the rows, events and ending an unheld one leaves
coalesce: a second TransferPass while one is out sends no request and
  raises no PassFinished; the first's PassFinished carries its own id
cancel: Background and GoingAway each drop the call, keep what earlier
  steps committed, leave the rest owed, run the flush; a late answer
  writes nothing and raises nothing; the same after SignOut, into the
  emptied database
interleave: a DeleteForever and a RemoveAttachment edit of the picture
  whose upload is out, and a SyncPass dispatched between two steps,
  each converge: the picture is not lost, the delete goes out
signed_out: a 401 at a transfer step moves the phase as a refused
  command does
events: a picture that lands raises its step's events in the fixed
  order; Uploading stands while an upload is out; PassFinished is last
schedule: no transfer named while one is out; one named after it
budget: a pass past its budget ends Completed with the rest owed (the
  existing tests, over the new figure)
bound: an upload slower than the fixed picture bound but above the
  floor rate finishes; one below it is Unreachable within the grown
  bound (scaled bounds, a local socket)
unchanged: keepclone-sync tests/attachments.rs passes unedited
shell: transferPass() on Accepted frees the clock at once; the next
  transfer is asked only once a schedule read names one again
```

### The pages and records

```yaml
application-api.md: the vocabulary (TransferPass -> Accepted; the
  PassFinished event and PassEnded); the transfer-ends table gains a
  "cancelled" row (failed: as it left it, offline: as it left it); the
  events section (PassFinished last, AttachmentsArrived per step, a
  transfer's events per step); the activity trap retitled and narrowed
  to the record pass, its binds kept; the schedule's absence while in
  flight; the tick measurement's numbers
attachments.md: "A pass ends at its budget" (D4, the new reason); the
  trap "A transfer that ends Completed may leave pictures owed" (2 s
  and "sized for a pass that holds the core"); the free trap's
  "nothing between them writes a note" re-argued; a new heading and
  trap: one transfer pass is in flight, a second is coalesced, and a
  cancelled one's late answer is dropped by ticket; the stall wait's
  reason (what it protects until F151: a drawing's held download)
sync.md: the bounds trap: the growing rule and the dead pooled
  connection's longer wait under it; "The native adapter needs a tokio
  runtime" if the LocalSet adds to it
bindings.md: the actor trap: the loop, the LocalSet, the Arrived
  envelope, why a call is 'static; "Two dispatch calls are not
  ordered" stays true (the ordered lane)
mobile/doc/architecture/sync.md: the one-guard paragraph: a transfer
  answers Accepted, the guard covers the call, the core keeps one of
  each pass in flight
ADR-0038: built_note's "a pass that waits at the network without
  holding the core" becomes the record pass alone (a transition fact,
  no Revisions entry); the "Not settled here" paragraph rewritten to
  what the maintainer settles on D1, with a Revisions entry
not edited: the design note (dated); ADR-0032 (its §4 and r4 become
  true for the transfer; the record is the target)
```

### The measurement (printed, not asserted; release, the host)

No phone is at hand, so the host with B117's tick harness
(`keystroke_over_a_session`, `doc/toolbox.md`) and the bridge harness
(`tool/measure`, against a local backend): what a command waits behind
a transfer, before (the whole pass, at 2b5d1bd) against after (the
longest step, the free's walk being the largest), with a picture to
upload; and an Edit's round trip over the bridge sent while a picture
uploads. Written into application-api.md's tick block and the result.
The typical hold on a phone stays open, as the design note says.

## Boundaries

```yaml
record_pass:  SyncPass, flush_on_exit, pass.rs, push.rs's pull and
              push, fetch.rs, rejoin.rs, Account::refresh_after: F151.
              push.rs changes only by read_storage's split
parked_too:   AttachmentBytes (download_blob), Devices, RevokeDevice
              stay held: F151. download_blob may call the shared halves
activity_trap: narrowed, not deleted (F151 deletes it with the record
              pass's per-step events)
the_guard:    sync.md's "One record pass is in flight per device" is
              about the record pass and is not edited
no_queue:     no persistent command queue, no shell-side batching, no
              second connection, no OS background sync
worker:       core/bindings/wasm untouched: F099's phase 3
free_walk:    blobs.rs's free_unnamed and its walk untouched (T027's);
              the free stays one transaction inside the first step
stall_wait:   FIRST_STALL_WAIT_MILLIS and LONGEST_STALL_WAIT_MILLIS
              unchanged (F151 re-sizes)
downloads:    the GET's body bound stays fixed (D5)
shell:        BridgeCoreClient's ordering untouched; "Sync now" and
              passNow untouched
design_note:  not edited
```

## Definition of done

Baseline each line before the first edit.

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
git diff main -- core/crates/keepclone-sync/tests/attachments.rs      # empty
grep -rn "TransferFinished" core/crates core/bindings/flutter/src/api.rs mobile/lib mobile/test   # nothing
grep -n "block_on(dispatched)" core/bindings/flutter/src/actor.rs       # nothing
grep -rn "PassEnded::Cancelled" core/crates/keepclone-core/src/application  # at least one
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate \
  && git -C ../../.. status --porcelain core/bindings/flutter \
       mobile/packages | grep -v '^??' | wc -l                        # 0 after the commit
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze                                       # no issues
cd mobile && fvm flutter test
cairn context core/crates/keepclone-core/src/application/sync.rs      # the activity trap's title names the record pass
cairn adr check
cairn arch check
cd core && KEEPCLONE_SERVER_URL=<own backend> cargo test -p keepclone-core \
    --test live_attachments -- --ignored                              # green, both paths
```

## Risks

```yaml
actor_test_needs_an_account: the load-bearing test drives a real
  session through the actor, and an open account needs an enrolment
  and a server. Shown by: the test's setup outgrowing the actor module.
  Proving the loop over a stand-in session whose call the test holds is
  an acceptable split, if the session-level held tests cover the rest
two_paths_diverge: the engine's async driver and the session's parked
  path each loop over the same steps; a fix to one loop that the other
  lacks. Shown by: live_attachments green on one path and red on the other
localset_misses_a_poll: an await on the actor that is not under the
  LocalSet leaves a call unpolled while a command runs, so the call's
  bound expires with no one reading it. Shown by: the actor test with
  a SyncPass dispatched while a download is held
dead_pooled_connection: under the grown bound an upload on a pooled
  connection that died with a network change waits up to the grown
  bound (about 11 min for 10 MiB) before it goes again; the record
  pass is unaffected. Shown by: a live run that switches networks; the
  no-progress bound (D5's alternative) is the fix if it bites
cancel_on_background_starves_slow_uploads: a person who leaves the app
  more often than an upload takes never gets it up (ADR-0021: no
  background sync). Named in attachments.md, not fixed here
t027_merge: T027 edits application/sync.rs and tests/application_sync.rs;
  whichever lands second rebases. Shown by: conflicts there
```
