# F151 plan: park the record pass at the network

Prepared at `d4517683` (main), reading F150's branch
`feat/F150-park-the-transfer-pass` at **`fa6d34f6`** (phase A only:
the transfer as steps, `http.rs`/`push.rs` request and answer halves,
`TransferPlan`, the growing upload bound). F150's phase B (the message
change, `Reply::Accepted`, `CoreEvent::PassFinished`/`PassEnded`, the
async actor with `Envelope::Arrived` and tickets, the held-response
harness) is not on the branch yet and is read from F150's `30-plan.md`
D2-D6 and its log. **Before execution, re-read this plan against
F150's landed sha**: every name below that F150 mints is F150's, and
where F150 landed it differently, F150's shape wins. F1 settled
2026-09-26; its code re-read at `08814195`.

## Decisions

### F1 The four read-before-write commands: one transaction (settled, 2026-09-26)

**Each of DeleteForever, MoveNote, PurgeLabel and KeepCopyContent reads
its check inside the transaction that writes** (the closure
`Storage::transaction` runs), and **`Storage::transaction` opens
`BEGIN IMMEDIATE`** (`transaction_with_behavior(TransactionBehavior::
Immediate)`, rusqlite 0.40), not deferred. ADR-0038 r8 and "One writer,
and what it serialises" stand as written. Prepared recommending B; the
maintainer chose A.

Why. Two transactions protect a check only while nothing else can
write between them. On the phone the one writer is a rule of the code,
not of the file (WAL; `locking_mode = EXCLUSIVE` is set on wasm only),
while the browser's pool VFS enforces it by lock. A check-then-act
across a parked wait is exactly where a page lands, and a later change
that parks or makes a helper async would break B with nothing at the
call site to show it. A's rule, "the check is read inside the writing
closure", is local and greppable, and the closure cannot await. Where a
guarantee is needed, the database's is preferred. IMMEDIATE puts any
read in a writing closure under the write lock from its first
statement, for every writer written later; with one writer it costs
nothing. **Rejected: B, one await-free step** (docs only, held by `&mut`
and no `await`): cheaper and identical for the person, but it rests on
how the owner schedules, which no call site shows.

```yaml
# at 08814195 -> under A, every read inside the writing closure
DeleteForever: note read, then delete_record's transaction (engine.rs:
  734-752) -> the stamp read from the row in it
MoveNote: rank_of x2, manual_order, write_rank one note per transaction
  (account/notes.rs:719-858), first_missing re-reads after a refusal ->
  existence, ranks, order, every rank in one; the refusal from its reads
PurgeLabel: resolve_label, labels_view, record_ids, strip_notes, then
  one write (labels.rs:192, 131-148) -> all in that write's
KeepCopyContent: notice, refused_as_unwritable x2, content, dropped
  addresses (rows.rs:105-127, copies.rs:52-73), then
  write_copy_onto_note's one transaction (engine.rs:838-875) -> in it
```

**The checks read the row, not the session**, which is memory the
transaction does not cover; every session operation commits its row, and
the kept copy (B117) spares an open note the decode. **The shape** (the
executor names it): one engine entry running a caller's check and
writes in one closure over the open connection (a record, a note row,
the labels record, the notices, the order via `note_index`; `merge_edit`,
the tombstone, the notice's removal). The account's closure touches
disjoint fields (`open_notes` beside `engine`), so its helpers become
free functions, not `&mut self` methods; sessions written through are
changed in memory inside it, as before each single write today.

**Through `Storage::transaction` today**: every database access of the
engine (84 sites in `keepclone-sync/src`, reads such as `held_notes`,
`record_ids`, `fork_notices` included; `keepclone-core` has none of its
own). Not through it, and unchanged: `get`/`set`, `schema_version`,
`checkpoint`, `clear_account_data`, `migrations::apply`. Read-only
engine calls take the write lock too; with one writer none contends.

### D1 The record pass as steps, on F150's shape (follows F150 D1, D2)

A `RecordPlan` on the engine beside F150's `TransferPlan`: the stage
(blob deletes, record deletes, a pull and why: drain, a push's
refusals, the exit flush's; the refetch; the room's storage read; the
push; the storage read after `account_full`; the retry of checkpoints
behind), its queues, the batch sent, the one call out.
`record_start(kind)` / `record_answer(answer)` return `Call(Request)`
or `Ended(outcome)`; `record_cancel()`, `record_in_flight()` as F150's.
`sync_pass`, `flush_on_exit`, `bootstrap` stay async drivers over the
same stages, so `keepclone-sync/tests` pass unedited. `send_blob_deletes`
and `download_blob` (transfer.rs:213-266) use F150's blob halves.

### D2 The refresh runs at the end of every step (open to veto)

Every step ends, with no await, in: the open notes refreshed
(account/notes.rs:485-532), the purged labels stripped from what that
step received (labels.rs:180; `purged_before` read at the step's top),
then `changed_notes` (application.rs:307-314), whose
`forget_reset_views` renews the log (editor.rs:103-106, 449-453). So a
fork reset applied in a page's transaction reopens the session and
restarts its view log before the actor takes the next envelope, and a
tombstone drops the session in the page's step. `nothing_reached` keeps
a step that moved nothing at zero decodes (B117). Views are reprojected
once per step that applied a row (a page, the refetch, a released
quarantine row, the account-records repair) and once at the end.
`refresh_after` (account.rs:321-332) goes. Alternative: refresh after
page and refetch steps only (two places to keep right, not one).

### D3 One record pass in flight: the engine refuses a second (open to veto)

The application coalesces a `SyncPass` while one is in flight:
`Accepted`, no stamp, no request, no `PassFinished` (F150 D6). Beneath
it `record_start` and the drivers answer `SyncError::RecordPassInFlight`
while a plan is parked, not F150's "a pass already in flight is
forgotten": forgetting a record pass mid-push loses its ack. A cancel
is the one early end. Alternative: F150's forget-on-start.

### D4 The messages (a vocabulary change: runs alone, bindings regenerated)

```yaml
Command::SyncPass:        answers Reply::Accepted (F150's), coalesced too
CoreEvent::PassFinished:  F150's; PassEnded gains Record { outcome }
                          (F150's plan names it); a refused record pass
                          ends Refused { failure }; a cancelled one
                          Cancelled; raised last, after the status
Reply::PassFinished:      stays: the Lifecycle flush's answer (D5)
Schedule.pass_in_flight:  new bool, true from Accepted to the step that
                          ends the pass; not durable (false at start)
Schedule.next_pass_at:    absent while a record pass is in flight, as
                          F150 made next_transfer_at
Status, Command, Failure: unchanged
```

The flag is what lets "Sync now" resolve on a status read (design note
point 2) and not on an event: a coalesced press gets no `PassFinished`
of its own, and a resubscribed sink misses one, while every flip of
the flag moves the schedule and raises `StatusChanged` (application/sync.rs
`restate`, 436-454). Alternative: no flag, Sync now waits for any
record `PassFinished` then reads status (stuck on a lost event).

### D5 Background, GoingAway, sign-out (open to veto)

`Background` and `GoingAway` cancel a parked record pass (and F150's
transfer) first: plan dropped, ticket moved on, a late answer writes
and raises nothing, `PassEnded::Cancelled` raised. Then `flush_on_exit`
runs **held**, driven to its end inside the Lifecycle command, answering
`Reply::PassFinished` as today (application/sync.rs:284-339), its steps
refreshing as D2. Sign-out drops the application and flushes nothing:
it empties the database (enrolment.rs:184-189). A cancel mid-push
leaves what a process killed mid-push leaves: rows queued and sent again
under the same change ids, a pulled echo retired by its change id
(apply.rs:130-133). Alternative: a parked flush answering `Accepted`,
whose end a process being killed may never see.

### D6 No budget for the record pass (open to veto)

Each page commits with its cursor, so a pass ended early loses nothing
and gains nothing: a checkpoint needs the drain in the same sync, so the
push waits for the drain whichever pass reaches it. A long pass holds
the one-pass guard, and what waits behind it is a coalesced `SyncPass`,
which loses nothing (the running pass seals after its drain; the
schedule names the next pass when it ends). A step holds the owner for
one page's transaction, its refresh and one reprojection; each wait is
bounded by B144's phases. So a first sync's page count bounds nothing a
person waits on. F150's 30 s budget answers a picture queued behind a
long download run, which has no record-pass counterpart. Alternative: a
time budget ending `Completed` mid-drain (more passes, no gain).

### D7 Devices, RevokeDevice, AttachmentBytes parked in F151 (open to veto)

Each is parked at its call(s) and answered **with its own reply when
the answer arrives** (`Devices`, `Done`, `Bytes`, or today's refusal):
the actor keeps the answer channel by ticket. The shell sends these
three after the lane's earlier commands and lets later ones go without
waiting (bridge_core_client.dart `send`), so bytes asked right after an
attach still see it. RevokeDevice is two calls; a row revoked elsewhere
between them answers 404 -> `NoSuchDevice` as now. Alternative: a task
of their own (they share nothing with the refresh).

### D8 The stall wait keeps its figures, not its reason (open to veto)

With `AttachmentBytes` parked a stalled body holds no command, only the
transfer's slot and the link. The figures (transfer.rs:44-57) stay;
their doc and attachments.md's "A stalled download's put-off has to
outlast the stall" are re-argued. Alternative: shrink them.

### D9 Sync now's refusal sentence comes from the status (open to veto)

The spinner stays until a schedule read says `!pass_in_flight`; a pass
that ended refused is said by the sync screen's status line. The
snackbar stays for a refused `SyncPass` command and a gone core
(sync_screen.dart:270-286). Alternative: word it from `PassEnded::Refused`.

### D10 B157 stays B157's; F151 does not widen it

A reopen failing in a step keeps its reset (notes.rs:485-499) and the
next step's refresh retries it: the pre-reset session's window runs to
the next step, not the next pass. The renew runs only on success. The
fix (refuse, or reopen before serving) stays B157's (v2.1), which
re-reads its paths after F151; B161 likewise.

### D11 U016 and B156

U016 (A recommended): after F151 the loss is what reaches the core
after the tombstone page's step (`NoteChanged` -> `Note` ->
`NoteNotOpen`). F151's tombstone test is the first half of U016's A
criterion; F151 rewrites U016's window section. B156 is reached only
through B157's window, which F151 does not widen.

## Analysis (at d4517683)

- **The hold.** `Application::dispatch` awaits `self.pass()` (application.rs:152,
  276-301): `account.sync_pass().await` (account.rs:282-286) then
  `refresh_after`, `reproject`, `changed_notes`, `announce_labels`,
  `raise_notices`, `restate`; `Reply::PassFinished`. The actor
  `block_on`s each dispatch (actor.rs:212-248; F150 replaces the loop).
- **The awaits in a record pass** (pass.rs:100-131, 148-165): blob
  deletes (transfer.rs:213-236, one DELETE each), record deletes
  (pass.rs:223-238), `pull_to_drain` (242-266, a POST per page, each
  `apply_page` one transaction with its cursor, 297-331; `finish_pull`
  333-344), `refetch_reset_notes` (fetch.rs:49-68, one fetch), `push`
  (push.rs:31-66: `room` may read storage 216-232; `deliver` 131-157
  POSTs, `record_ack` 164-198 retires and moves the cursor in one
  transaction, a full refusal reads storage 153-155;
  `answer_by_pulling` 72-84 drains again, `retry_behind_checkpoint`
  109-129 delivers again). Seal, gate, account records and compaction
  are synchronous. `rejoin.rs` has no await (it runs before the account
  opens). `bootstrap` (fetch.rs:26-46) is called only from enrolment
  (enrolment.rs:533), before a session serves commands.
- **Events** are raised after the pass (application.rs:289-300) or, on
  refusal, `pulled()` (sync.rs:316-322). Activity is `record_pass` ->
  `activity_of(received, sent)` after the pass (sync.rs:343-349,
  status.rs:197-212), whose doc repeats the trap.
- **The four guard dependencies** (sync.md:293-328): `record_ack`'s
  contiguity (push.rs:183-191) and the echo skip (apply.rs:127-133);
  `record_ack` retiring from `queued` (push.rs:172-177, `retire`
  apply.rs:551-571; B146); `pass_moved` cleared at each top (pass.rs:101,
  149); `own_sequences`, `received_records`, `pulled_to_end` single on
  the engine (engine.rs:394-395, pass.rs:311-344; transfer's
  `next_download` reads `pulled_to_end`, F150 transfer.rs).
- **New interleavings** (commands between a pass's steps): an `Edit`
  between the pull request and the page merges into the row the page
  merges into (r9, the CRDT); `DeleteForever` between the push and its
  ack forgets the record's outbox rows (engine.rs:734-752), and the ack
  then retires rows already gone and writes sizes onto a tombstoned
  record the next pass purges (harmless, pinned by a test); an
  `OpenNote` between a request and its page is seen by the page's
  `Reader` (built in the step, pass.rs:302-310). Waiting rows (B143) and
  the seal are written only in page and seal steps; commands never seal.
  The index (T027) is invalidated by the database, whoever writes.
- **The shell**: the clock awaits `syncPass()` under one guard
  (sync_clock.dart:211-233, core_sync.dart:11-17); `passNow` (121-131)
  serves Sync now (sync_screen.dart:270-286) and Foreground
  (sync_running.dart:136-139); `BridgeCoreClient.send` chains every
  command (bridge_core_client.dart:86-99).

## Implementation Strategy

Engine first, with the drivers kept, so the sync crate's suite proves
the split before anything parks; then the account's step path with the
refresh per step; then the application's start, resume, coalesce,
cancel and events; then the actor's deferred replies and the three
parked commands; then the four commands in one immediate transaction
each (F1), proven against the parked pass; then the shell and the
pages. Rejected on the way: a
refresh deferred to the drain (the fork-reset window reopens); a status
field instead of a schedule one (the clock reads the schedule);
parking the exit flush (D5); a record budget (D6).

## Files to Modify

```yaml
keepclone-storage/src/lib.rs, tests/storage.rs: IMMEDIATE, its doc (F1)
keepclone-sync/src: pass.rs (RecordPlan, the step API, drivers, module
  doc), push.rs (push, room, deliver, answer_by_pulling, retry as
  stages), fetch.rs (refetch, fetch_records split; bootstrap a driver),
  transfer.rs (send_blob_deletes split, download_blob's halves public,
  D8's doc), engine.rs (and F1's one-transaction entry), note_index.rs
  (the order over an open connection), error.rs, lib.rs
keepclone-core/src/account.rs, account/notes.rs, labels.rs: the step
  API, the refresh and strip per step; refresh_after gone; F1: the
  move path, purge_label, copies.rs, delete_record read in the closure
keepclone-core/src/application/{notes, labels, rows}.rs: F1's refusals
  from the one transaction (first_missing's second read gone), docs
keepclone-core/src/account/attachments.rs, devices.rs, keys.rs (send):
  request and answer halves for the three parked commands (D7)
keepclone-core/src/application.rs, application/{sync, status, editor,
  notes, labels, rows, devices, session, messages}.rs: start, resume,
  coalesce, cancel, per-step events and activity, the flag, deferred
  replies, signed-out at resume; the docs of F1 and activity_of
keepclone-core/tests: every SyncPass driven to PassFinished
  (application_sync, _editor, _copies, _purge, _rows, _index, session,
  account_sync, keystroke_over_a_session); the new tests
bindings/flutter/src/actor.rs: answer channels kept by ticket; its test
frb_generated.rs, mobile/packages/keepclone_core/lib/src/rust/**:
  regenerated
mobile/lib/core/core_sync.dart, bridge_core_client.dart,
  mobile/lib/sync/sync_clock.dart, sync_screen.dart, and the tests and
  fakes answering Command_SyncPass or the three parked commands
docs: below
```

## Task Checklist

Phase A, the sync crate (no message change):

1. The record pass as stages on the engine (D1), each answer applied in
   the transaction(s) it has today; drivers over them.
2. The engine's guard (D3), `record_cancel`.
   Gate: the core's three lines; no existing file under
   `keepclone-sync/tests/` modified. Hand-off entry in `40-log.md`.

Phase B, the facade and the actor (runs alone: D4 regenerates):

3. `messages.rs` (D4).
4. The account's step path: refresh, strip, reset hand-off per step
   (D2); the three parked commands' halves (D7).
5. The application: start (stamp, flag, first step), resume by ticket,
   coalesce, per-step events and activity (Uploading latched in the step
   that sends a non-empty batch, Downloading in a page step that brought
   foreign work), the ending slot, `PassFinished` last; cancel on
   Background/GoingAway before the held flush (D5).
6. The session: resume routing, the signed-out check at resume, a late
   answer after sign-out writing nothing.
7. The actor: deferred replies by ticket; its test.
8. Tests; regenerate; the core's gates. Hand-off entry.

Phase C, the four commands in one transaction (F1; core only):

9. `Storage::transaction` opens `BEGIN IMMEDIATE`, its doc saying why;
   the storage test.
10. The engine's one-transaction entry; the order via `note_index` over
    the open connection, walked with the fill as a writer's is.
11. The four per F1's table (the move one transaction, not one per
    note); their docs and comments (the pages below); the tests; the
    core's gates. Hand-off entry.

Phase D, the shell, the pages, the proof:

12. `syncPass()` reads `Accepted`; Sync now and Foreground's `passNow`
    wait for a schedule read with `!passInFlight`; the clock frees its
    guard at `Accepted`; the three commands off the lane (D7); D9.
13. The pages and records (below); U016's window section.
14. `live_sync` and the other live tests against a backend of one's
    own; the measurement; `50-result.md`.

### What the tests have to prove (claims, not recipes)

```yaml
actor, load-bearing: an Edit sent through the actor while a pull page
  is held is answered before the page is released; PassFinished
  reaches the sink after it. Red at the base
held, every await: a blob delete, a record delete, a first and a middle
  page, the refetch, the room's storage read, the push, the storage
  read after account_full, answer_by_pulling's pull, the retried push:
  an Edit, a SplitLine and a SetPinned dispatched while each is out are
  answered, and the pass ends with the rows, events and ending an
  unheld one leaves
refresh in the step: a page that rewrites the open note: an Edit drawn
  before it and sent after it is rebased and merges into the new row;
  a fork reset: an Edit naming a view drawn before it is ViewOutOfDate,
  and the reset row sealed after the next keystroke holds no pre-fork
  change; a tombstone: the session is gone in the page's step, the copy
  holds every keystroke committed before the page, NoteChanged precedes
  PassFinished
the four commands (F1): a page's answer queued at the step boundary
  beside the command, in each order; check and act see one state:
  DeleteForever / the note restored: NoteNotInTrash, or tombstoned and
    the restore met as ADR-0013 says; MoveNote / the previous neighbour
    deleted: NoSuchNote naming it and nothing written, or the move
    written (a spread whole or not at all); PurgeLabel / the label
    restored: LabelNotInTrash, or purged; KeepCopyContent / the note
    deleted: NoSuchNote naming it, notice and copy as they were, or kept
storage, immediate (native): while a closure has only read, a second
  connection on the file (busy_timeout 0) cannot write; after the
  commit it can. Red at the base (a deferred WAL reader blocks nothing)
per step: a status read while the second page is held says
  Downloading; one while the push is held says Uploading; StatusChanged
  and NoteChanged arrive before PassFinished
first sync: a command dispatched between two of many pages is answered
  before the next page is released
the guard, each dependency:
  ack_echo: a second SyncPass while the push is held sends no pull; after
    the ack no own row is imported or counted as received
  retire_from_batch: the same, and the record's delta bytes counted once
  pass_moved: the first pass's counts and activity survive the
    coalesced second
  engine_state: record_start with a plan parked is RecordPassInFlight
    and changes nothing (own_sequences, received_records, pulled_to_end)
interleave: a DeleteForever of a note whose rows are in the held push:
  after the next pass the note is gone on the server and nowhere back
cancel: Background and GoingAway while a page and while the push is
  held: nothing of the held answer lands, the cursor is where the last
  applied page left it, the flush runs and answers PassFinished,
  PassEnded::Cancelled is raised; after SignOut a late answer writes
  nothing into the emptied database
signed_out: a 401 at a page moves the phase as a refused command does
parked_too: Devices, each call of RevokeDevice, and AttachmentBytes of a
  picture not held: an Edit sent meanwhile is answered first; the reply
  carries its own command id
schedule: pass_in_flight true from Accepted to the ending step,
  next_pass_at absent meanwhile, StatusChanged at each flip
shell: Sync now's spinner stays until a status read says not in flight,
  a press coalesced into a running pass included; a transfer fires while
  a record pass is in flight; bytes asked after an attach see it
unchanged: keepclone-sync's existing tests unedited and green; a tick
  that moves nothing decodes the open note 0 times (application_sync)
```

### The pages and records

```yaml
core/doc/architecture/sync.md: "The pass" (steps with the network
  between them, the refresh per step); the trap "One record pass is in
  flight per device" retitled to the engine refusing a second, and
  rewritten on D3 with its binds (pass.rs, push.rs, application/sync.rs);
  "A local edit's import never waits": the reset reopened in the step
  that applied it, not "in the same command"; the bounds trap's "a
  silent server holds the core" -> holds its pass
application-api.md: the vocabulary (SyncPass -> Accepted, PassEnded::
  Record, Schedule.pass_in_flight); "Why each shape" at 171, 192, 230:
  read in the transaction that writes; MoveNote's "a storage error
  midway" becomes nothing written; KeepCopyContent's SD steps 1-2
  inside step 5's transaction; the events section (per step; "at most one per open view per step"); what
  a reprojection costs (per page on a first sync); the tick trap's
  refresh row; the trap "The activity is reported after the pass, not
  during it" DELETED (maintainer authorises at the gate)
attachments.md: the stall wait's reason (D8); AttachmentBytes parked
bindings.md: the actor trap: deferred replies by ticket; which commands
  answer outside the ordered lane
mobile/doc/architecture/sync.md: Sync now resolves on the schedule's
  flag; the clock's one guard covers a call, the core one pass per kind
ADR-0038: built_note loses "a pass that waits at the network without
  holding the core" (as F150 leaves it) and "a command's read before it
  writes inside the transaction that writes" (a status sentence,
  removed, not reworded: F151 builds it), for the gate; r8, "One
  writer" and the Revisions untouched
code docs (F1): the "no shared transaction" comments in application/
  notes.rs (2), labels.rs, rows.rs argued from the one transaction;
  write_spread's "a write fails midway" gone
storage.md: "Another crate writes ... through Storage::transaction"
  says it is IMMEDIATE, and why
not edited: ADR-0032 (r4 and §4, §5 become true; the record is the
  target); the design note (dated); ADR-0040
```

### The measurement (printed, not asserted; release, the host)

What a command waits behind a record pass, before (the whole pass) and
after (the longest step: a page's apply, its refresh and one
reprojection), at N = 1,000 and 10,000 notes on a first sync
(`keystroke_over_a_session`'s harness, `doc/toolbox.md`); and an Edit's
round trip over the bridge while a page is held (`tool/measure`). Into
application-api.md's tick block and the result.

## Boundaries

```yaml
worker:        core/bindings/wasm untouched (F099's phase 3)
enrolment:     bootstrap stays a driven pass inside Join (no session
               serves commands then)
rejoin:        rejoin.rs untouched
apply:         apply_pulled's per-row rules untouched; the page stays one
               transaction with its cursor
transfer:      F150's steps, budget, bounds untouched but for
               send_blob_deletes' split, download_blob's halves and the
               stall wait's doc
keys:          Passphrase, SetPassphrase, RemovePassphrase, RestoreKeys,
               RecoveryKit, ApiKeys, MintApiKey, RevokeApiKey stay held
               (a finding, not this task)
merge_edit:    B050's refusal unchanged; B157 and B161 not fixed here;
               B146 not fixed (the guard keeps it harmless)
four commands: their refusals and order unchanged; F1 moves the reads
storage:       only Storage::transaction turns IMMEDIATE
adr:           no ADR-0038 change for F1; built_note and the trap
               deletion are record edits for the gate
no_queue:      no persistent command queue, no shell batching, no second
               connection, no OS background sync
shell:         BridgeCoreClient's ordered lane for every other command
               unchanged
design_note:   not edited
```

## Definition of done

Baseline each line before the first edit; `<base>` is the commit the
branch starts from.

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
git diff --diff-filter=M <base> -- core/crates/keepclone-sync/tests/   # empty
grep -n "fn refresh_after" core/crates/keepclone-core/src/account.rs   # nothing
grep -rn "one command runs at a time\|one command at a time\|a pull only inside\|a pull happens only inside" \
  core/crates/keepclone-core/src core/doc/architecture/application-api.md   # nothing
grep -rn "serialized command API" core/crates/keepclone-core/src core/doc   # nothing
grep -rn "need no shared transaction\|needs no shared transaction" \
  core/crates/keepclone-core/src                                     # nothing
grep -n "TransactionBehavior::Immediate" core/crates/keepclone-storage/src/lib.rs   # one
grep -rn "RecordPassInFlight" core/crates/keepclone-sync/src          # at least one
grep -n "Reply_PassFinished" mobile/lib/core/core_sync.dart            # nothing
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate \
  && git -C ../../.. status --porcelain core/bindings/flutter \
       mobile/packages | grep -v '^??' | wc -l                        # 0 after the commit
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze                                       # no issues
cd mobile && fvm flutter test
cairn context core/crates/keepclone-core/src/application/status.rs | grep -c "reported after the pass"   # 0
cairn adr check
cairn arch check
cd core && KEEPCLONE_SERVER_URL=<own backend> cargo test -p keepclone-core \
    --test live_sync --test live_convergence --test live_account \
    --test live_session --test live_attachments -- --ignored          # green
```

No grep proves a check is read in its writing closure; the review asks
of each of the four: is every value its refusal or write depends on
read from the connection that closure was handed, none from a session
or an earlier call? The result names the F1 and immediate tests.

## Risks

```yaml
f150_lands_otherwise: phase B's names or envelope differ from its plan.
  Shown by: the re-read before execution; F150's code wins
b158_merge: B158 (in progress) edits pull_to_drain, apply.rs, push.rs,
  rejoin.rs; its mark clears in the page's transaction and its
  reconciliation runs at the drain before finish_pull: both stay in
  those steps, and an open note it forgets is dropped by that step's
  refresh. Order only: whichever lands second rebases
two_paths_diverge: the drivers and the parked path over the same
  stages. Shown by: live_sync green on one path and red on the other
reprojection_per_page: a first sync of 10,000 notes reprojects each open
  view per page. Shown by: the measurement; the fallback (reproject at
  the drain) is a behaviour change for the maintainer
sqlite_busy: BEGIN IMMEDIATE waits (rusqlite's 5 s busy_timeout) only
  on a second connection to the file; the core opens one. Live tests
  open several Storage on different files. Tests reopening a device's
  file beside a live Storage (session.rs storage(), wrong_half_message;
  account_keys, attachments, rejoin) are single-threaded and never
  overlap two transactions: unaffected. Shown by: cargo test
session_before_commit: an open session written inside the closure keeps
  its change in memory if the transaction rolls back; it lands with its
  next write, as after a failed single write today. Shown by: review
deferred_reply_after_start: a Start or resubscribe while a parked call is
  out; its reply finds no caller. Shown by: the actor test (harmless)
duplicate_bytes: a tile and the transfer fetch one address at once.
  Shown by: a test with two held GETs of it
cancel_mid_push: the batch stored, the ack dropped, the flush resends.
  Shown by: the cancel test, nothing counted twice (B162 the neighbour)
```
