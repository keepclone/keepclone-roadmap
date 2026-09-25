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
  today:   Account::refresh_after (account.rs:321-337), after the whole
           pass
  here:    in the page's apply step: apply the page and refresh the open
           notes it touched with no await between them
invariants re-founded on one transaction (the report's guarantee 1, and
  "Risks, ranked" 2):
  DeleteForever: the stamp read and the tombstone in one transaction; no
                 pulled restore lands inside it
  MoveNote:      its neighbour read in the transaction that writes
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
  D022 deferred to this task
coalescing:
  a SyncPass while one is parked is coalesced (PassInFlight): one record
  pass in flight per device, which the cursor echo and ADR-0040 r12 rest
  on (D022's trap)
reply:
  SyncPass answers Accepted; PassFinished carries the outcome as F150
  built for the transfer; the shell's clock and "Sync now" read status
  for the truth
cancellation:
  Background, GoingAway and sign-out cancel a parked pull mid-page (the
  page's transaction is atomic; queued rows stay) and run their own
  flush
parked_too:
  Devices, RevokeDevice, AttachmentBytes: they await the network and
  touch the session only at their ends
```

**U016 re-read.** Keystrokes typed during the wait are applied before
the pull lands, so the window in which a keystroke is queued behind the
pass that purges its note shrinks from a pass to one round trip over
the bridge; most of U016 dissolves. This task re-reads U016 against
that window and says in its result what is left of it; whether a rescue
into the copy is still wanted is U016's, not this task's.

## Open (the implementation choice, for preparation)

How the borrow is kept off each await in `pass.rs`, `push.rs`,
`fetch.rs`, `rejoin.rs` and the blob downloads: first the shared-cell
discipline (the borrow dropped before every await; runtime-checked),
later the pass as a sans-IO state machine (compiler-checked). F150 will
have proved one of them on the transfer pass.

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
  row; a fork reset re-opens the session in the step (a keystroke after
  it does not push pre-fork history); a tombstone drops the session and
  the copy holds every keystroke committed before the page. Each
  tested with the held harness.
- `DeleteForever` and `MoveNote` hold under a pull landing between two
  commands: tested, and their doc paragraphs argue from one transaction.
- `StatusChanged` and `NoteChanged` arrive per step; a test sees the
  downloading activity before `PassFinished`. The ADR-0032 trap is gone
  from `application-api.md`, and `cairn context` no longer lists it.
- A `SyncPass` while one is parked is coalesced; `Background`,
  `GoingAway` and sign-out cancel a parked pull between pages and run
  their own flush.
- `Devices`, `RevokeDevice` and `AttachmentBytes` are parked the same
  way, each tested with a held response.
- The shell's clock and "Sync now" resolve on the status read after
  `PassFinished` for the record pass, as F150 did for the transfer.
- U016's description is updated with the window this leaves.
- The core and mobile gates are clean; the bindings are regenerated.

# Evidence

- The design note `doc/design-notes/2026-09-26-sync-off-the-command-path.md`
  and the maintainer's decisions of 2026-09-26
- The design report behind it: "What is there now" (every write already
  one transaction), "B — one actor, the pass parked at the network"
  (the five guarantees), "The path" (phase 2), "Risks, ranked" (1, 2)
- `core/crates/keepclone-core/src/account.rs:321-337` (`refresh_after`);
  `core/crates/keepclone-sync/src/pass.rs` (`apply_page`), `push.rs`
- `core/doc/architecture/application-api.md`: "Why each shape is the
  shape it is"; "The activity is reported after the pass, not during it";
  "A tick reads the open note from the kept copy"
- `U016`, `B088`, `B117`, `B119`; `D022` (the founding rule and the
  deferred trap deletion); `F150` (the loop, the harness, the reply)
