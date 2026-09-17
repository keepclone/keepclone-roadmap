# Plan — F098: make every record a CRDT document over the core's sync

**Three phases, one executor each, in sequence**, on a branch holding
F101. Phase A is the document crate: the horizon checkpoint (proved
first), clock-driven timestamps, and the account records' maps with
their meaning (no Docker). Phase B is the sync crate and the facade:
record types, the checkpoint rule, notes, the fork, bootstrap (no
Docker). Phase C is the live convergence tests, the docs and the ADRs
(Docker, a stack of its own), the whole done gate, `50-result.md` and
`roady task review F098`. Each phase ends with a `## Handoff after Phase
<X>` entry in `40-log.md`: what passes, the surface the next phase builds
on, what deviated.

**Phase A's first step is a gate.** If a device holding full history
cannot import a checkpoint cut at the horizon, stop, log what Loro did,
and hand back to the maintainer: the fork path and the checkpoint shape
change with it, and nothing after that step is written on a guess.

# Analysis

What F101 leaves (read its `50-result.md` and `core/doc/architecture/
sync.md` first; the names below are its plan's and may have moved):

- `keepclone-document`: `SyncSurface` split out of `Document`; `MapRecord`
  over a Loro map, full-history checkpoints, caller-supplied timestamps.
  `export_checkpoint()` is a shallow snapshot at the current frontier
  (`src/loro/document.rs`); `from_checkpoint` opens blank; `import`
  reports `BehindCheckpoint` (trap on `document.md`). `MetaKey` has no
  `forked_from` or `copy_cause` (`src/model.rs:560`). The session's
  post-import repair is `commit_outside_undo` (`src/session.rs`,
  `src/loro/document.rs`).
- `keepclone-sync`: the engine with the sealed header (`type` `settings`
  only), `sync_records`/`sync_outbox`/`sync_quarantine`/`sync_cursor`,
  `record_changed`/`close`/`sync_pass`/`flush_on_exit`, the checkpoint
  policy seam (first push only), a 5 s cadence constructor value,
  `FakeServer`.
- `keepclone-core`: `Account` with `settings_get`/`settings_set`, the
  pass, status; `tests/live_sync.rs` with its account and enrolment
  support.
- The server: `kind`, `pulled_through_seq`, coverage, three checkpoints,
  no claim.

The Dart client is the specification for the account records' meaning:
`frontend/lib/notes/domain/{labels_snapshot,label_entry,label_service,
labels_record_handler}.dart`, `frontend/lib/auth/domain/
{devices_snapshot,device_name_service}.dart`,
`frontend/lib/settings/domain/**`, `frontend/lib/account_bootstrap.dart`,
and for the copy `frontend/lib/sync/domain/fork_outcome.dart` and
ADR-0027. Read for behaviour.

# Implementation Strategy

## A — the document crate

**Timestamps from the caller.** Every commit of a note document takes
its timestamp from the caller (Loro's `set_next_commit_timestamp`), as
`MapRecord` already does; the session passes it through. F097's trap on
merge intervals stands: a commit inside the interval keeps the first
timestamp.

**The horizon checkpoint.** `export_checkpoint_at(horizon: Timestamp)`:
a shallow snapshot whose cut is the newest causally closed set of changes
all older than the horizon; with no such change, the cut is the start
(a full snapshot). Its sibling `compact_to(horizon)` replaces the
document's own state by that checkpoint, so a device carries deleted
content no further back than the horizon (ADR-0040 r6). Importing a
checkpoint whose cut lies beyond what this document's history reaches is
an error the sync layer can tell from a malformed row (reuse
`BehindCheckpoint` if that is what Loro reports, else a new variant, named
for it).

**Account records.** `MetaKey` gains `ForkedFrom` and `CopyCause`. Over
`MapRecord`, three typed views, each with its reads and writes and no
sync knowledge:

```yaml
Settings:  labels_record_id, devices_record_id (absent until set),
           trash_window_days (7), snapshot_cadence_seconds (5),
           recovery_kit_saved (never written false); reading a default
           writes nothing, writing the value in force writes nothing
Labels:    id -> {state: active|trashed|merged|purged, name, merged_into};
           create, rename, trash, restore, purge; resolve(id) always
           answers (merged follows to its target, purged answers none);
           two active entries with one name collapse to the lower id,
           the other written merged(<lower id>), by whichever device
           reads it first, idempotently
Devices:   device_id -> {name}; rename
```

Purge strips a label from notes; that write is the facade's in B, since
the crate's `Labels` knows no notes.

## B — the sync crate and the facade

**Types.** The header's `type` gains `note`, `labels`, `devices`; each
maps to its surface. A record of a type this build does not know stays
held (F101).

**Checkpoint rule.** The policy seam becomes: a record pushes a
checkpoint when the log holds none, or when the padded bytes of the
deltas this device pushed since the record's last checkpoint it knows of
reach that checkpoint's padded size. `sync_records` gains the two sizes.
Pulled checkpoints reset the count. F101's no-checkpoint-while-held-or-
pending rule stands.

**Notes.** `HORIZON = 90 days`, a constant. A note's checkpoint is
`export_checkpoint_at(now - HORIZON)`, and writing one runs
`compact_to` on the stored document. An account record's checkpoint is
the full `MapRecord` export. A note open in a session imports on pull
and the session's anchors carry the caret (F097); the repair the session
writes after an import marks the record changed, so the next
materialise exports it.

**The fork.** On pull, a note whose checkpoint (or a delta) fails to
import because this document's history does not reach the cut:

```yaml
1: build a copy — a new random record id, a document holding this
   device's current state of the note (text, line attributes, meta,
   labels, attachments set), forked_from = the note's id, copy_cause =
   horizon, rank = rank_between(none, lowest) as ADR-0015 mints, the
   title as the user wrote it
2: drop the note's queued outbox rows (they are in the copy)
3: reset the note: its document from the pulled checkpoint and tail
4: queue the copy (its first push is a checkpoint)
5: record a notice {note id, copy id, cause} the facade lists and the
   shell acknowledges; nothing asks the user
```

One transaction for 1–5. A note behind within the horizon imports and
does not fork. A delta from someone else that fails the same way (a
writer that pushed without pulling) is held, not forked: only the device
behind makes the copy.

**Bootstrap.** A fresh account binding (cursor 0, no records):
`records:fetch` the derived settings id, then the labels and devices
records it points at, apply them, then the ordinary pass. A fetch that
finds nothing is a new account and writes nothing.

**Pointer race.** Creating the labels or devices record writes its
pointer in settings in the same local transaction. When a pulled settings
state points at a different record than this device created, this device
copies its entries into the pointed-at record (same ids; the map merge
resolves the rest), deletes its own record (`DELETE /sync/records/{id}`)
and forgets it.

**Cadence.** The engine reads `snapshot_cadence_seconds` from settings
each time it schedules; F101's constructor value is the default when
settings holds none.

**Facade.** `Account` gains: notes (create, list, open a session over a
note, close it, the session's operations as F097 names them, trash
state), labels (create, rename, trash, restore, purge — purge strips the
id from every note carrying it, in one transaction), devices (rename,
list), `bootstrap`, fork notices (list, acknowledge). Nothing else.

**Fake.** `FakeServer` gains what the fork test needs and no coverage
rule: a test seeds its log with a horizon checkpoint and tail written by
another engine.

## C — live tests, docs, ADRs

`core/crates/keepclone-core/tests/live_convergence.rs` (every test
`#[ignore]`, `KEEPCLONE_SERVER_URL`, fails unset), over F101's live
support, one test per criterion row. The horizon test ages one device by
its clock: the other device writes edits and checkpoints at `now`, the
aged device's pending edit is stamped more than ninety days earlier with
its cursor behind the compacted rows. A test clock per device is the
port F101 built.

## Shapes rejected on the way

- **A horizon configured per account**: a number nobody sets, which two
  devices could disagree on; one constant (orchestrator).
- **Every N deltas**: a count says nothing about bytes; the size rule
  bounds a fresh device's download to about twice a checkpoint.
- **Forking on the receiver** of an unimportable delta: every other
  device would each make a copy of the same edit; only the device behind
  forks.
- **Deriving the labels and devices record ids** to remove the pointer
  race: `doc/encryption.md` keeps them random behind the settings
  pointer; the race is repaired instead. The maintainer may prefer the
  derivation (escalated).
- **Keeping `updated_at` per label entry and comparing it**: a second
  merge rule beside the CRDT's; Loro's order decides.
- **Full-history note checkpoints**: grow with every edit ever made
  (F097's 3.1× measurement), where the horizon cut bounds it.

# Files to Modify

```yaml
# Phase A
core/crates/keepclone-document/src/{document,model,session,lib}.rs
core/crates/keepclone-document/src/loro/{document,map_record}.rs, src/account/{settings,labels,devices}.rs (new), src/account.rs
core/crates/keepclone-document/tests/{sync_surface,account_records}.rs
# Phase B
core/crates/keepclone-sync/src/** and tests/**, test support, FakeServer
core/crates/keepclone-storage/src/migrations.rs    step 0003: sizes, notices, created-record markers
core/crates/keepclone-core/src/{lib,account}.rs, tests/facade.rs
# Phase C
core/crates/keepclone-core/tests/live_convergence.rs
doc/toolbox.md (the live row names both files)
core/doc/architecture/{sync,document}.md, core/doc/architecture.md
doc/architecture/{records,account-records,sync-loop,history}.md, doc/architecture.md
doc/differences-from-keep.md                        a copy on the horizon; label merge order
doc/adr/{0018,0027,0039,0040}*.md                   built, built_note, a Revisions entry each
```

# Task Checklist

## Phase A — the document crate (no Docker)

1. Baseline: `cd core && cargo test` green.
2. **Gate:** caller-supplied timestamps on note commits, then
   `export_checkpoint_at` and a test proving a device holding full
   history imports a checkpoint cut at the horizon. Fails: stop (above).
3. Tests proving: a document opened from a horizon checkpoint merges a
   delta written inside the horizon and refuses one from before it with
   the error the fork reads; `compact_to` keeps the text and attributes
   and refuses the same old delta; a checkpoint with nothing older than
   the horizon is a full snapshot.
4. `ForkedFrom`, `CopyCause`.
5. `Settings`, `Labels`, `Devices` views, with tests on both peer orders
   proving: settings defaults write nothing; `recovery_kit_saved` true on
   one and untouched on the other is true on both; labels created on two
   devices with different names both resolve; with one name, one active
   label and the other merged into it on both; renames on both read one
   name; a trashed label resolves; a purged one resolves to none; a
   `merged` chain resolves to its end.
6. Handoff entry.

## Phase B — sync crate and facade (no Docker)

7. Types, the checkpoint rule, the horizon constant, note checkpoints
   with compaction, repair marked changed, cadence from settings.
8. The fork in one transaction; notices.
9. Bootstrap; pointer race repair.
10. Facade surface as listed.
11. Engine tests on the fake proving: the checkpoint rule's threshold on
    both sides for a note and for labels; a note checkpoint is cut at the
    horizon; a repair after import is exported; a note behind the horizon
    forks once with `forked_from`, drops its queued rows, resets, queues
    the copy, lists a notice; a note behind within the horizon does not
    fork; a delta from another writer that cannot import is held, not
    forked; bootstrap fetches settings then its pointers before pulling;
    two created labels records converge on the pointed-at one with every
    entry; purging a label strips it from the notes carrying it.
12. Handoff entry.

## Phase C — live, docs, ADRs (Docker)

13. A stack of your own; the live convergence tests proving every live
    criterion; F101's live tests still green; stack down with `-v`.
14. Docs: `records.md` (every record a document; the sealed header's
    types; what a note's metadata is now), `account-records.md` (maps,
    Loro's order, the pointer race), `sync-loop.md` (the fork on the
    horizon replaces "Forks"), `history.md` (the horizon, local
    compaction), core `sync.md` and `document.md` (horizon checkpoint;
    the trap's last paragraph answered), toolbox row,
    `differences-from-keep.md`.
15. ADRs: ADR-0039 and ADR-0040 `built` and `built_note` true; ADR-0027
    a Revisions entry for the horizon copy as built; ADR-0018 built for
    records as documents.
16. Whole done gate; `50-result.md`; `roady task review F098`.

# Boundaries

- **`backend/` is untouched.** A server change this task seems to need
  goes back to the maintainer, since F101 closed the wire.
- **`frontend/**` is untouched.**
- **Bindings and the playground are not changed.**
- **F097's editing rules are not changed**: no operation's behaviour, no
  undo rule, no carrier rule; the session gains a timestamp input and
  nothing else.
- **`loro` stays in the document crate's manifest and `src/loro/`**; the
  account views speak `MapRecord`, the sync crate `SyncSurface`.
- **No second merge rule**: no timestamps compared in the account
  records.
- **The horizon applies to notes only**; an account record's checkpoint
  keeps its whole history.
- **Only the device behind forks**; a receiver holds.
- **No attachments' bytes, no rejoin reconciliation, no history view**
  (F089), no background sync.
- **Phase A touches only `keepclone-document`; Phase B no doc outside
  `core/doc/slices/`; Phase C changes no behaviour.**

# Definition of done

Each toolchain line is its `doc/toolbox.md` row (the live row as F101
wrote it). `A`, `B`, `C` mark the phase that must pass it; Phase C runs
all.

```sh
cd core && cargo fmt --check                                  # A: clean
cd core && cargo clippy --all-targets -- -D warnings          # A: clean
cd core && cargo test                                         # A: green, no network
cd core && cargo build --target wasm32-unknown-unknown \
    -p keepclone-wasm                                         # A: builds
cairn arch check                                              # B: no new finding
WEB_PORT=9102 BACKEND_PORT=8102 \
    docker compose -p keepclone-f098 up --build -d            # C
cd core && KEEPCLONE_SERVER_URL=http://localhost:8102 \
    cargo test -p keepclone-core --test live_sync -- --ignored         # C: green
cd core && KEEPCLONE_SERVER_URL=http://localhost:8102 \
    cargo test -p keepclone-core --test live_convergence -- --ignored  # C: green
docker compose -p keepclone-f098 down -v                      # C
cairn adr check                                               # C: no findings
roady task check                                              # C: no findings

cd core && cargo test -p keepclone-document -- --list 2>/dev/null \
  | grep -c 'full_history_imports_a_checkpoint_cut_at_the_horizon'   # A: 1
cd core && cargo test -p keepclone-core --test live_convergence \
  -- --ignored --list 2>/dev/null | grep -c 'dragged_on_both_comes_out_once'  # C: 1
grep -rn "loro" core/crates/keepclone-sync/Cargo.toml         # nothing
grep -rn "HORIZON" core/crates/keepclone-sync/src | head -1   # B: one definition site
grep -n "^built:" doc/adr/0040-*.md                           # C: built: partial
    # built_note names only the history view (F089)
git diff --stat -- backend frontend core/bindings core/playground     # all: empty
```

# Risks

- **R1 — Loro's shallow snapshot is not importable where the plan needs
  it** (the gate). What shows it: step 2's test. The answer is the
  maintainer's.
- **R2 — "causally closed and older than the horizon" is not a frontier
  Loro can export**, or finding it walks the whole oplog on every
  checkpoint. What shows it: step 3's tests, and a checkpoint of the
  state-size example's note taking long. Log the cost.
- **R3 — timestamps inside a merge interval.** A commit inside Loro's
  interval keeps the first timestamp (F097's trap); an aged-clock test
  that commits twice fast may not age the second commit. The horizon test
  must commit outside the interval or set it to zero for the test.
- **R4 — the fork copies what should have merged.** A device only
  slightly behind but with a pending import could read as behind the
  horizon. What shows it: the within-horizon test with a pending row.
- **R5 — the pointer race repair loses an entry** when a label is edited
  on the losing record after the copy. What shows it: a fake test editing
  the loser between the copy and the delete.
- **R6 — collapse by the lower id disagrees with the Dart client's
  rule.** Read `labels_record_handler.dart` in Phase A; if it collapses
  otherwise, follow it and log it.
- **R7 — the live suite is slow.** Each row enrols devices; share one
  account per test file where rows do not interfere.
