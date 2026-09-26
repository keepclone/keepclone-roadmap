# Park the record pass at the network, and refresh an open note in its page's step

# Abstract

After F150 the transfer pass waits beside the person's commands, but
the record pass (`SyncPass`: deletes, pull pages, seal, gate, push)
still holds the core across every network wait. So a checklist return's
row, a pin or an undo sent during a pull waits for the whole pass; the
sync icon pulses after the download, never during it; and the open note
is refreshed once, after the pass, by `Account::refresh_after`. The
invariants that make that refresh safe are argued from the hold ("one
command at a time with a pull only inside `SyncPass`"), which D022
records may no longer be argued from. Phase 2 of the design the
maintainer chose on 2026-09-26.

# Context

The design note `doc/design-notes/2026-09-26-sync-off-the-command-path.md`
("Why B", "Settled with the maintainer, 2026-09-26") and the report
behind it ("B — one actor, the pass parked at the network": the five
guarantees under B).

**Every write the pass makes is already one short transaction**: a pull
page and its cursor commit together (`pass.rs` `apply_page`), the push's
ack and cursor together (`push.rs`), the seal, the gate and compaction
each their own. The awaits sit between transactions, never inside one;
only the borrow spans them. What has to move is the refresh.

```yaml
the_refresh:
  today:   Account::refresh_after (account.rs:321-332), after the whole
           pass
  here:    at the end of every step, the page's included: apply the
           page and refresh the open notes it touched with no await
           between them
invariants re-founded on one transaction (the plan's F1, settled by
  the maintainer on 2026-09-26: the check read inside the writing
  closure, every transaction BEGIN IMMEDIATE; the report's guarantee 1,
  and "Risks, ranked" 2):
  DeleteForever: the stamp read and the tombstone in one transaction; no
                 pulled restore lands inside it
  MoveNote:      its neighbours, ranks and every rank it writes in one
                 transaction, the refusal's id from those reads
  PurgeLabel:    the trashed-label read and the purge in one transaction
                 (labels.rs:189-191 argues from delete_forever's "one
                 command at a time"; application-api.md:224-232)
  KeepCopyContent: the two notes' reads and the copy in one transaction
                 (rows.rs:122-123: "one command runs at a time, so none
                 comes")
  fork_reset:    the session re-opened IN the step, or a keystroke merges
                 pre-fork history into the reset row
  tombstone:     the session dropped in the step; the copy (B088) taken
                 in the page's transaction from the row, which holds every
                 keystroke committed before it
  ordinary import: the CRDT (merge_edit merges into the row; B117's kept
                 copy invalidated by bytes, re-kept by the step)
  the docs:      "Why each shape is the shape it is" and refresh_after's
                 paragraphs re-argued from "one transaction"
events_per_step:
  StatusChanged and NoteChanged raised per step, so the icon pulses while
  pages come in. ADR-0032 r4 ("entered at once") becomes true in the
  core; the trap "The activity is reported after the pass, not during
  it" (core/doc/architecture/application-api.md) is DELETED here, which
  D022 deferred to this task, and with it the doc comment on
  activity_of (core/.../application/status.rs:197-202) that repeats it
coalescing:
  a SyncPass while one is parked is coalesced (PassInFlight): one record
  pass in flight per device. The trap D022 landed ("One record pass is
  in flight per device, and the engine does not refuse a second",
  core/doc/architecture/sync.md) names what rests on it, and the guard
  covers each:
    ack_echo: record_ack's contiguity test (push.rs:184-187) reads
      "nothing interleaved" from a cursor that cannot see a pull
      already sent from it; the ack steps the cursor and retires the
      rows, and the in-flight page then re-imports this device's own
      rows as foreign work (apply.rs:99-125)
    retire_from_the_batch: record_ack retires from the batch it sent,
      not from the outbox, so a delta a concurrent pull retired counts
      twice toward the checkpoint rule; B146 fixes that at the source,
      and this guard is what keeps it harmless until then
    pass_moved: cleared at each pass's top
    engine_state: own_sequences, received_records and pulled_to_end
      (read by transfer.rs:319) exist once on the engine, shared by any
      second pass
  not_guarded: the checkpoint's pulled_through_seq, which seal.rs
    stamps in the export's own transaction (D022 found it needs none,
    so ADR-0040 does not rest on this guard)
first_sync_pages:
  a first sync pulls every page under one hold today; B144 bounds each
  page, not the number of pages. Parking the pass at each page is where
  that count stops holding the core: a first sync's pages yield to the
  person's commands between them
reply:
  SyncPass answers Accepted; PassFinished carries the outcome as F150
  built for the transfer; the shell's clock and "Sync now" read status
  for the truth
cancellation:
  Background, GoingAway and sign-out cancel a parked pass between steps
  (the page's transaction is atomic; queued rows stay); Background and
  GoingAway then run their own flush, and sign-out flushes nothing (it
  empties the database)
parked_too:
  Devices, RevokeDevice, AttachmentBytes: they await the network and
  touch the session only at their ends
```

**The fork-reset gap stays shut** (from B050's preparation,
2026-09-26). Today `refresh_after` reopens the session from the reset
row inside the same command (`account/notes.rs:514-519`), so no keystroke can
merge between the reset and the reopen. B050's argument that a local
edit's import cannot answer pending rests on it ("Why a local edit's
import cannot wait": every edited document descends from the row it is
merged into, and a reset is the one shrink of the stored version); a
session still holding pre-reset history, merged into the reset row, is
the case that argument does not cover. Parking the
record pass opens exactly that gap unless the reopen happens in the
page's step with no await before it, so preparation must show the gap
shut, not assume it. B050 makes `merge_edit` refuse a pending local
import, which is what turns a breach into a loud refusal rather than a
row stored without the edit; it does not make the breach harmless.
The same step has to restart the open note's view log (B151's restart,
folded by B155 into `Editors::renew` and the floor, editor.rs:103-106,
reached through `forget_reset_views`, 449-453): a view drawn before the
reset must be refused, not rebased. A reopen that fails is B157's, not
this task's; this task must not widen that window.

**U016 re-read.** Keystrokes typed during the wait are applied before
the pull lands, so the window in which a keystroke is queued behind the
pass that purges its note shrinks from a pass to one round trip over
the bridge; most of U016 dissolves. This task re-reads U016 against
that window and says in its result what is left of it; whether a rescue
into the copy is still wanted is U016's, not this task's.

## Settled

How the borrow is kept off each await is settled by F150 (D1, the
maintainer, 2026-09-26): the pass as sans-IO steps, the request a
`'static` call owning a clone of the `Http` port, its answer an inbox
envelope. `rejoin.rs` has no await and does not change. How the four
read-before-write commands are re-founded is settled by the maintainer
(2026-09-26, the plan's F1): on one transaction, as ADR-0038 r8 is
written, each reading its check inside the closure that writes, and
`Storage::transaction` opening `BEGIN IMMEDIATE` so a read there is
under the write lock from its first statement. Two transactions hold
only while nothing else writes between them; on the phone the one
writer is a rule of the code, not a lock on the file, and a
check-then-act across a parked wait is where a page lands. One await-free
step of the owner was the rejected alternative: it rests on how the
owner schedules, which no call site shows.

# Goal

While a record pass is out, every command the person sends is answered
at once, the sync status says what the pass is doing as it does it,
and every guarantee the pass and the open note rely on stands on one
transaction rather than on the pass holding the core.

# Acceptance Criteria

- The held-response harness (F150's) holds every await of the record
  pass in turn and dispatches an `Edit`, a `SplitLine` and a `SetPinned`
  meanwhile: each is answered. Red at the base.
- A page that rewrites the open note refreshes it in the same step: a
  keystroke dispatched right after the page lands merges into the new
  row; a fork reset re-opens the session in the step (an operation
  naming a view drawn before it is `ViewOutOfDate`, and a keystroke
  after it does not push pre-fork history); a tombstone drops the session and
  the copy holds every keystroke committed before the page. Each
  tested with the held harness.
- `DeleteForever`, `MoveNote`, `PurgeLabel` and `KeepCopyContent` each
  read their check inside the transaction that writes: the trash
  stamp and the tombstone; the three ids, the ranks and every rank the
  move writes (one transaction, not one per note), its refusal naming
  the id from those reads; the label's state, the labels record and
  the stripped notes; the notice, both notes and the copy's content.
  With a pulled page (a restore, a deleted neighbour, a restored
  label, a deleted note) queued at the step boundary beside each, in
  either order, the check and the act see one state: tested. Their doc
  paragraphs and comments argue from the one transaction, and none
  from "one command at a time, a pull only inside SyncPass" (a grep of
  `keepclone-core/src` and `application-api.md` finds none).
- `Storage::transaction` opens every transaction `BEGIN IMMEDIATE`, its
  doc saying why; a native test shows a second connection on the same
  file cannot write while a closure that has only read is open.
  ADR-0038 is not revised for this.
- `StatusChanged` and `NoteChanged` arrive per step; a test sees the
  downloading activity before `PassFinished`, and uploading while the
  push is out. The ADR-0032 trap is gone from `application-api.md`,
  `cairn context` no longer lists it, and `activity_of`'s doc comment
  no longer repeats it.
- A first sync of many pages answers a command dispatched between two
  of its pages (held harness).
- A `SyncPass` while one is parked is coalesced (`Accepted`, no request,
  no `PassFinished` of its own), the engine refuses a second record
  pass while one is parked, and a test shows each of the four things
  the sync.md trap names (the ack's echo, the retire from the batch,
  `pass_moved`, the engine-level state) intact with a second `SyncPass`
  dispatched while the first is parked.
- `Background` and `GoingAway` cancel a parked pass between steps
  (nothing of the held answer lands, `PassEnded::Cancelled`) and run
  their own flush; after sign-out a late answer writes nothing.
- `Devices`, `RevokeDevice` and `AttachmentBytes` are parked the same
  way and answered with their own replies, each tested with a held
  response; the shell sends them outside its ordered lane.
- The schedule says whether a record pass is in flight; the shell's
  clock frees at `Accepted`, and "Sync now" resolves on the first
  status read that says the pass is no longer in flight, a press
  coalesced into a running pass included.
- U016's description is updated with the window this leaves.
- The core and mobile gates are clean; the bindings are regenerated.

# Evidence

- The design note `doc/design-notes/2026-09-26-sync-off-the-command-path.md`
  and the maintainer's decisions of 2026-09-26
- The design report behind it: "What is there now" (every write already
  one transaction), "B — one actor, the pass parked at the network"
  (the five guarantees), "The path" (phase 2), "Risks, ranked" (1, 2)
- `core/crates/keepclone-core/src/account.rs:321-332` (`refresh_after`);
  `core/crates/keepclone-sync/src/pass.rs` (`apply_page`), `push.rs`
- `core/doc/architecture/application-api.md`: "Why each shape is the
  shape it is"; "The activity is reported after the pass, not during it";
  "A tick reads the open note from the kept copy"
- `U016`, `B088`, `B117`, `B119`; `D022` (the founding rule and the
  deferred trap deletion; its `50-result.md` Follow-up names the four
  things the guard protects); `F150` (the loop, the harness, the reply)
- `core/doc/architecture/sync.md` "One record pass is in flight per
  device, and the engine does not refuse a second" (landed at 63f37ef);
  `push.rs:172-187` (`record_ack`), `apply.rs:99-125`, `transfer.rs:319`
- `core/crates/keepclone-core/src/application/labels.rs:189-191`,
  `rows.rs:122-123`, `status.rs:197-202`
- `B144`'s preparation (2026-09-26): each page bounded, the page count
  not; `B146` (the retire from the batch)
- `B050`'s preparation (2026-09-26): the reset-to-reopen gap is the
  invariant a local import's settling rests on, and its refusal in
  `merge_edit` is what makes a breach loud; `B151`: the view log across
  a reset
