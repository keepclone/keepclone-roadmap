# Log — F098

## Baseline (Phase A, before the first edit)

Branch `feat/F098-sync-as-deltas-and-checkpoints` cut from `main` at 610dc76
(F101 merged).

```text
cd core && cargo fmt --check                     clean
cd core && cargo clippy --all-targets -D warnings clean
cd core && cargo test                            384 passed, 0 failed, 5 ignored
cargo build --target wasm32 -p keepclone-wasm    builds
grep -c full_history_imports_a_checkpoint_cut_at_the_horizon   0
grep loro keepclone-sync/Cargo.toml              nothing
git diff --stat backend frontend core/bindings core/playground  empty
```

## Phase A — plan reconciled with F101 as built

The plan predates F101's result. Corrections, each read from F101's
`50-result.md`, its log and `core/doc/architecture/sync.md`:

- **The wire.** `pulled_through_seq` travels with a checkpoint push and is
  never stored; the push deletes the record's deltas at or below it and all
  but three checkpoints; pulls and `records:fetch` send a record's newest
  checkpoint, its stored deltas and tombstones. There is no coverage rule.
  `pulled_through_seq_behind_checkpoint` is a retry. The plan's Analysis
  ("coverage", "three checkpoints, no claim") and Strategy B's "Fake: no
  coverage rule" read against that: `FakeServer` already implements
  delete-at-or-below.
- **`SyncSurface` sits beside `Document`** with a blanket impl, not split
  out of it; `MapRecord` implements it directly. Phase A adds the horizon
  checkpoint and the local export to both traits.
- **The engine reads time from its `Clock` port** (`now_millis`), not from
  arguments; `MapRecord::set` takes Unix seconds. The document crate's
  `session::Clock` is a different trait (milliseconds from any origin, for
  the typing step) and stays as it is.
- **The horizon constant already exists**: `HORIZON_MILLIS` (90 days) and
  `EXIT_WITHOUT_PULL_MARGIN_MILLIS` (30 days) in
  `keepclone-sync/src/pass.rs`, the exit flush pushing deltas without a
  pull while the last drained pull is inside 60 days. Phase B reuses it;
  the plan's `HORIZON = 90 days` and its gate line
  `grep -rn "HORIZON" keepclone-sync/src | head -1` point at it.
- **A note's local bytes** (F101's Follow-up): `sync_records.document` is
  `RecordDocument::to_local`, currently `export_checkpoint()`. Added in
  Phase A as `export_local`/`from_local` on `Document` and `SyncSurface`
  (full snapshot, history kept); Phase B wires `to_local`/`from_local` to
  them. Not in the plan's checklist; F101 named it F098's.
- **Pointer race** (the maintainer's decision, 2026-09-17, recorded as
  theirs): labels and devices record ids stay random per account behind the
  settings pointer. A device adopts the first labels or devices record id
  it sees and republishes its local entries there; on CRDTs the republish
  merges the local map into the adopted record. This replaces the plan's
  "copy entries into the winner and delete its own" (Strategy B's "Pointer
  race", step 9, step 11's "two created labels records converge", R5). No
  further effort goes into two devices creating an account at the same
  moment. The security claims stay (a dump cannot tell a record's kind or
  the label count).
- **No history narration** in comments or docs (the maintainer,
  2026-09-17): nothing has shipped.

## Phase A

**Gate passed.** `full_history_imports_a_checkpoint_cut_at_the_horizon`
(`tests/sync_surface.rs`): the phone writes on days 0, 10 and 100, the
laptop catches up after day 10 and writes on day 60 offline, the phone
exports a checkpoint cut at day 50, and the laptop imports it: applied,
nothing pending, both converge on all four edits. That the checkpoint is
really cut is proven beside it: a document opened from it refuses a delta
written against day 0 (`BehindCheckpoint`).

**Loro does not refuse a checkpoint cut after history the importer lacks;
it reports the import pending.** Probed: a device that last saw day 0
importing the day-50 cut got `Ok {applied: false, pending: true}`, the
checkpoint's changes parked inside the document waiting for dependencies
no row will ever bring. The plan said to reuse `BehindCheckpoint` "if that
is what Loro reports, else a new variant, named for it": it is the new
`DocumentError::BehindCut`. `LoroDocument::import` reads the blob's
metadata first (`LoroDoc::decode_import_blob_meta`): a shallow snapshot
whose start frontiers this document's version does not include is refused
with nothing applied; a blank document, a delta and a full snapshot pass
through. Phase C's trap on `document.md` should say this.

**How the cut is found** (`src/loro/horizon.rs`): per peer, the run of
changes stamped before the horizon, from the document's own shallow root;
then shrunk until every included change's dependencies are included (Loro
keeps timestamps ascending along history, so this is already closed for
anything Loro wrote; bytes from a peer are checked, not trusted). Empty
means the start, which a shallow export reads as the whole history. Loro
then reduces the frontiers to one common ancestor, so the cut can sit
further back than the horizon, never nearer. R2's cost, measured once on
the state-size example's note (40 lines, 63 KB of history) with a
throwaway example, deleted: the walk and export at the frontier 0.65 ms,
the full-history case 11 ms, release build.

**Timestamps.** `Document::stamp_commits_at(at)` and
`Session::stamp_commits_at(at)` (the session's one new input), plus
`LoroDocument::new_at(at)` for the body's first `\n`. Every explicit commit
carries the stamp and the stamp is put back on the transaction Loro opens
after it, so an undo's own commit and an export's implicit commit carry it
too (`every_commit_is_stamped_with_the_time_the_caller_gave` covers undo).
Loro clamps a stamp older than the newest change the document holds up to
that change's (`a_stamp_older_than_the_history_reads_as_its_newest`): an
aged-clock test in Phase C must write the aged edit before the device
imports anything newer (R3's cousin).

**Plan correction — local bytes and the surface the sync crate reads.**
`Document` and `SyncSurface` gain `export_checkpoint_at(horizon)`,
`compact_to(horizon)`, `export_local()` and `from_local(bytes)`. On
`MapRecord` the checkpoint at any horizon is its full snapshot and
`compact_to` does nothing (an account record never forks); its local bytes
are its checkpoint. On a note, local bytes are Loro's full snapshot, which
on a compacted document keeps its own shallow root.

**Account views** (`src/account.rs`, `src/account/{settings,labels,devices}.rs`),
each owning a `MapRecord` (`over`, `record`, `into_record`):

- A label entry is **one text value per label id**, `active:<name>`,
  `trashed:<name>`, `merged:<id>` or `purged`: `MapRecord` holds scalars,
  and one value per entry keeps the Dart client's entry-level merge (a
  concurrent rename and trash settle on one whole entry, by Loro's order).
  An unreadable value reads as no entry.
- `Settings::adopt_labels_record_id` / `adopt_devices_record_id` implement
  the maintainer's rule: the first id seen stays, a candidate is written
  only when none is. The republish is an import:
  `a_labels_record_republished_into_the_one_adopted_keeps_every_entry`
  imports one device's labels record (its own random id, its own history)
  into another's, both peer orders, and every entry survives, because Loro
  merges root containers by name.
- Rename of a trashed label makes it active, creating a trashed label's
  name restores that id, trash/restore/purge act on what the id resolves
  to, and purge answers every id resolving to the target (the facade strips
  them in Phase B) — all as the Dart `LabelService` does.

**Escalation (R6 against a Boundary; default taken: the plan's lower id).**
The Dart client collapses two active labels sharing a name to the *oldest*
by `updated_at`, ties by id (`LabelService._oldestFirst`). R6 says follow
the Dart rule; the Boundary "no timestamps compared in the account
records" forbids it. `collapse_duplicate_names` keeps the lowest id.
Aliases resolve either way; what differs is which spelling survives.

**Escalation (a dependency; default taken: none added).** The Dart
`namesMatch` folds case, `ß` to `ss` and strips diacritics
(`removeDiacritics`), so "Café" and "Cafe" are one name there. The views
fold case and `ß` only; stripping accents in Rust needs a decomposition
table (`unicode-normalization`), a new dependency the maintainer has not
agreed to.

**Escalation (for Phase B; no default needed yet).** `compact_to` reopens
the document: the undo stack is empty afterwards. Compacting a note while a
session over it is open takes the user's undo away; Phase B should compact
the stored bytes of a note that is not open, or at close.

**Escalation (default taken: fallback kept).** A note document nobody
stamped reads the system clock (Loro's default), because the playground and
the state-size example construct documents without a stamp and are behind a
Boundary.

`MetaKey` gains `ForkedFrom` and `CopyCause` (text), in `MetaKey::ALL`, and
the registers test reads them back.

## Handoff after Phase A

**What passes.**

```text
cd core && cargo fmt --check                        clean
cd core && cargo clippy --all-targets -D warnings   clean
cd core && cargo test                               412 passed, 0 failed,
                                                    5 ignored (384 baseline;
                                                    +10 sync_surface, +18
                                                    account_records)
cargo build --target wasm32 -p keepclone-wasm       builds
cairn arch check                                    10 notices, all "unused",
                                                    as F101 left them
grep -c full_history_imports_a_checkpoint_cut_at_the_horizon   1
grep loro keepclone-sync/Cargo.toml                 nothing
git diff --stat backend frontend core/bindings core/playground   empty
history-wording grep over added lines and new files   runtime states only,
                                                    reworded anyway
```

Tests added: `tests/sync_surface.rs` — the gate; a horizon checkpoint
merges a delta from inside the horizon and refuses one from before it
(`BehindCheckpoint`); a device behind the cut is refused the checkpoint
(`BehindCut`, nothing applied); compaction keeps text, heading and bold and
refuses the same old delta; a compacted document keeps writing as the same
peer and its delta imports elsewhere; nothing older than the horizon keeps
all history; stamps on commits and undo; an old stamp clamps; the local
export keeps the history a delta is exported from.
`tests/account_records.rs` — settings defaults write nothing; a chosen
setting travels; `recovery_kit_saved` true on one and untouched on the
other is true on both (both orders); the first labels record id stays;
labels with different names both resolve (both orders); one name collapses
to one active label with the other merged into it on both (both orders,
and a collapse on one device settles the other and is written once, with
`Straße`/`STRASSE`); concurrent renames read one name (both orders); a
clashing rename writes nothing; trash, restore, create-restores-trashed,
create of an active name; purge resolves to none and names its aliases; a
chain of aliases resolves to its end; an alias loop resolves to none; a
republished labels record merges into the adopted one (both orders); a
device rename travels; concurrent device renames converge (both orders).

**The surface Phase B builds on** (`keepclone-document`):

```yaml
Document / SyncSurface (blanket for every Document; MapRecord direct):
  export_checkpoint_at(horizon: Timestamp /* unix s */) -> Vec<u8>
  compact_to(horizon) -> ()          # note: reopens, same peer, undo empty
  export_local() -> Vec<u8>          # what sync_records.document should hold
  from_local(bytes) -> Self
  import(bytes) -> ImportOutcome | BehindCheckpoint | BehindCut | MalformedBytes
Document only: stamp_commits_at(at)
LoroDocument::new_at(at); Session::stamp_commits_at(at)
DocumentError::BehindCut             # the fork signal: a checkpoint cut after
                                     # this device's history
MetaKey::{ForkedFrom, CopyCause}     # "forked_from", "copy_cause"; Text
Settings::over(MapRecord): labels_record_id, devices_record_id,
  adopt_labels_record_id(candidate, at), adopt_devices_record_id(candidate, at),
  trash_window_days (7), set_trash_window_days, snapshot_cadence_seconds (5),
  set_snapshot_cadence_seconds, recovery_kit_saved, mark_recovery_kit_saved
Labels::over(MapRecord): entries, entry, resolve -> Option<(id, LabelEntry)>,
  create(id, name, at) -> Option<id>, rename -> bool, trash, restore,
  purge -> BTreeSet<id to strip>, collapse_duplicate_names(at) -> bool
Devices::over(MapRecord): name, names, rename
all views: record(), into_record()
```

Horizon arithmetic for Phase B: `HORIZON_MILLIS` is milliseconds in
`keepclone-sync`, the document takes Unix seconds; `horizon = (now_millis -
HORIZON_MILLIS) / 1000`.

**Escalations**, all above: the collapse survivor (lowest id, against the
Dart client's oldest); name folding without accent stripping (no new
dependency); compaction empties undo; an unstamped document reads the system
clock; `BehindCut` as a new variant because Loro reports pending.

## Phase B

**Baseline** (Phase A's tree, before the first edit): `cargo test` 412
passed, 0 failed, 5 ignored; fmt, clippy clean; `cairn arch check` 10
notices, all "unused".

**Orchestrator decisions on Phase A's escalations** (recorded as the
orchestrator's, the maintainer being unavailable):

1. *No system clock fallback.* `LoroDocument::new(at)` is the one
   constructor of a new note (`new_at` and `Default` gone); every document
   the crate opens, and every `MapRecord`, runs `set_record_timestamp(false)`,
   so an unstamped commit carries the newest timestamp the document holds
   and Loro reads no clock. The facade's `Account` takes its clock as a
   port (`open_with`); `SystemClock` is the adapter `Account::open` wires.
   The playground's boundary is lifted: `seed` creates at the page's time
   and each pane stamps its commits with it. Rebuilt; driver 15 of 15.
2. *Compaction clears undo:* a note is compacted only when no session has
   it open (`SyncEngine::open`/`close`), tested by
   `an_open_note_keeps_its_history_and_is_compacted_after_close`.
3. *Duplicate label names keep the lowest id; names fold case and ß→ss, no
   accents, no new dependency.* Unchanged from Phase A; for the maintainer.
4. *No narration.* Diff grepped; two `(F098)` comment references reworded.

**Plan corrections** (each a fact the plan did not have):

- **A behind note that owes nothing gets no copy.** The fork copies only
  when the note has a due edit or outbox rows; otherwise it resets, with no
  notice. Everything the device delivered is in the account's history and
  so in the checkpoint's state; a copy would duplicate the note with
  nothing of the user's in it (R4's "copies what should have merged").
- **A fork fetches the note again.** A delta stored between a checkpoint's
  `pulled_through_seq` and its own `seq` arrives before the checkpoint in a
  pull, is imported into the old state and goes with it at the reset. The
  reset marks the note `refetch_due`; the pass `records:fetch`es it after
  the pull. `a_forked_note_fetches_again_a_delta_its_checkpoint_does_not_hold`
  fails without it.
- **Pointer race, as the maintainer decided:** after each pull a device
  merges every labels/devices record it created that the settings do not
  point at into the one they do. A losing record that never left the
  device is forgotten; one the server holds stays there, unread (no
  DELETE: the decision replaced copy-and-delete, and a delete could lose a
  third device's edit, R5).
- **When compaction runs:** retiring a note checkpoint sets `compact_due`;
  the pass's last step compacts such notes that are not open and have
  nothing due, queued, held or pending. Nothing a re-export starts from is
  then behind the cut.
- **Sizes are envelope lengths, counted at retire** (what the server
  stores); a pulled or retired checkpoint resets the tail. The default
  policy is `TailAsLargeAsCheckpoint`; `FirstRowOnly` survives only in test
  support, for the full-account fixture whose premise is deltas that stay
  deltas.
- **A write that merges nothing schedules nothing**, and creates no row.
- **Migration 0003** adds `checkpoint_bytes`, `deltas_bytes`,
  `created_here`, `compact_due`, `refetch_due` and `sync_notices`.
- **Phase B touched the document crate** beyond the plan's file list: the
  clock change (decision 1) and `Settings::chosen_snapshot_cadence_seconds`,
  since a default of 5 cannot say the account never chose.
- **Facade tests** are `keepclone-core/tests/account_sync.rs`, not
  `facade.rs` (which is the vectors); they include the engine's
  `tests/support/` by `#[path]` so both crates test against one fake.
- The gate line `grep -rn "HORIZON" keepclone-sync/src | head -1` also
  matches `HORIZON_CAUSE` (`fork.rs`) and uses of `HORIZON_MILLIS`; the one
  definition is `pass.rs`.

**Docs Phase C must correct** (Phase B edits no doc outside slices):
`core/doc/architecture/document.md` still says `set_record_timestamp: true`;
`core/doc/architecture/sync.md` still lists F098's items as unbuilt, four
tables, a seven-step pass, and a facade over the system clock only.

## Handoff after Phase B

**What passes.**

```text
cd core && cargo fmt --check                        clean
cd core && cargo clippy --all-targets -D warnings   clean
cd core && cargo test                               433 passed, 0 failed,
                                                    5 ignored (412 at B's
                                                    baseline; +9 sync notes,
                                                    +6 sync account_records,
                                                    +6 core account_sync)
cargo build --target wasm32 -p keepclone-wasm       builds
cairn arch check                                    10 notices, all "unused"
playground driver (built, served on :8798)          15 of 15 passed
grep loro keepclone-sync/Cargo.toml                 nothing
grep -c full_history_imports_a_checkpoint_cut...    1
git diff --stat backend frontend core/bindings      empty
git diff --stat core/playground                     src/lib.rs (decision 1)
```

Engine tests (`keepclone-sync/tests/notes.rs`): two devices merge a note
with no copy; the checkpoint rule's both sides for a note and for a labels
record; a note checkpoint refuses a delta from behind the horizon and
merges one from inside; an open note is not compacted, and is after close;
a note behind the horizon forks once (copy with `forked_from`,
`copy_cause`, a rank; queued row dropped; reset; copy pushed as a
checkpoint; one notice; a second pass forks nothing); behind within the
horizon merges its queued row with no copy; a delta pushed without pulling
behind a checkpoint is held (`behind-checkpoint`) on the compacted writer
and on a fresh device, never forked; a forked note fetches again the delta
its checkpoint lacks. `tests/account_records.rs`: bootstrap fetches
settings, then its pointers, then pulls; a new account's bootstrap writes
nothing; a bound device goes straight to its pass; labels records created
on two devices converge on the adopted one with every entry; one name on
two devices collapses to one active label; the account's chosen cadence
schedules. Facade (`keepclone-core/tests/account_sync.rs`): a note open
on both shows the other's typing after a pass and a held anchor resolves;
a repair an import leaves to an open note is pushed and read on the other
device; purge strips stored and open notes; a label rename and a device
name travel; a new note ranks first; an open note a fork resets reopens on
the account's state.

**The surface Phase C's live tests drive** (`keepclone_core`):

```yaml
Account<H = NativeHttp, C = SystemClock>:
  open(storage, keyring_json, ServerConfig)          # reqwest, system clock
  open_with(storage, keyring_json, ServerConfig, http, clock)
  settings_id, settings_get, settings_set, close_record, delete_record
  bootstrap().await, sync_pass().await, flush_on_exit().await  # each then
                                               # refreshes open notes
  status, close
  notes:   create_note() -> id (created open, CreatedAt, rank first),
           notes() -> Vec<NoteListing{id, note}>, note(id) -> Note,
           open_note, close_note, edit_note(id, NoteOperation) -> Edit,
           note_anchor(id, at) -> Anchor, note_resolve(id, &Anchor)
  NoteOperation: InsertText, DeleteText, Backspace, DeleteForward,
           SplitLine, JoinWithPrevious, CaretMoved, ToggleMark, ClearMarks,
           SetHeading, ShowCheckboxes, HideCheckboxes, SetChecked,
           UncheckAll, DeleteCheckedItems, AppendItem, Indent, Outdent,
           Drag{line, gap}, DeleteLine, TitleInsert, TitleDelete,
           SetMeta{key, value}, AddLabel, RemoveLabel, Undo, Redo
  labels:  labels() -> BTreeMap<id, LabelEntry>, resolve_label,
           create_label(name) -> Option<id>, rename_label -> bool,
           trash_label, restore_label, purge_label
  devices: device_names(), rename_device(device_id, name)
  forks:   fork_notices() -> Vec<ForkNotice{note_id, copy_id, cause}>,
           acknowledge_fork_notice(copy_id)
re-exported: Note, Line, Edit, Heading, Mark, MetaKey, MetaValue, Anchor,
  AttachmentRef, Checklist, ChecklistItem, LabelEntry, Clock, SystemClock
record types (sealed header): settings, labels, devices, note
```

For the aged-clock live test: give each device its own `Clock` through
`open_with(.., NativeHttp::new(), clock)`; an edit is stamped with the
account's clock at the operation, and Loro clamps a stamp older than the
note's newest change up to it (Phase A), so the aged device must type
before it imports anything newer. A checkpoint is written only when the
tail reaches the last checkpoint's size, so the fresh device writing the
horizon checkpoint needs enough deltas (or several passes) to cross it;
the live server keeps three checkpoints and sends the newest.

**The fork path as built.**

```text
SD  a device back after more than the horizon

 pass ─▶ pull page (one transaction)
          row: note checkpoint ─▶ import ─▶ DocumentError::BehindCut
          fork::behind_horizon
            1 reset = blank ⊕ checkpoint (malformed → held instead)
            2 owes (due_at or outbox rows)?  copy = local doc
                + forked_from, copy_cause=horizon, rank above all,
                new random id, due now, notice row
            3 drop the note's outbox and quarantine rows
            4 note := reset, versions at it, has_checkpoint,
                checkpoint_bytes, refetch_due
            5 engine.reset_records += note
      ─▶ refetch_reset_notes: records:fetch the note, apply, clear flag
      ─▶ keep_account_records ─▶ seal (copy: checkpoint) ─▶ push
      ─▶ compact idle notes
 Account::sync_pass ─▶ refresh_open_notes: a reset note's session reopens
 receiver of an unimportable delta: BehindCheckpoint ─▶ quarantined, held
```

**Escalations for the maintainer** (defaults taken): duplicate names keep
the lowest id (the Dart client keeps the oldest by `updated_at`); names
fold case and ß only, no accent stripping; a behind note owing nothing
resets with no copy and no notice; a losing labels/devices record the
server already holds is left there unread rather than deleted; a copy (or
a new note) whose lowest neighbour rank this build cannot insert before
keeps the note's rank (or none).

## Phase C

**Baseline** (Phases A and B's tree, before the first edit): the stack of
this phase's own came up with the backend on 8102; `cargo test` 433
passed, 0 failed, 5 ignored, as Phase B handed off.

**Orchestrator instructions for this phase** (recorded as the
orchestrator's): docs stay true in this change, core `document.md` and
`sync.md` rewritten and every root page this task makes wrong fixed;
`differences-from-keep.md` gains an entry only for a user-visible
difference outside the concurrency catch-all, without claiming Keep's
behaviour where nothing recorded it; ADR edits as the plan names them,
Revisions one or two sentences, `built` truthful, no narration, the diff
grepped; `50-result.md`'s Follow-up names the four open defaults.

**Plan corrections.**

- **Web port.** `WEB_PORT=9102` was held by another process (a Dart
  tool on 127.0.0.1:9102); the web container failed to bind, the backend
  came up on 8102. Re-upped with `WEB_PORT=9122 BACKEND_PORT=8102`; the
  live tests need only the backend. Taken down with `-v` on the same
  project name.
- **The live support is shared.** `live_sync.rs` carried its account,
  device and HTTP helpers inline; they moved to
  `keepclone-core/tests/live_support/mod.rs`, with `open_on(clock)` added,
  and both live files include it. No test of `live_sync` changed.
- **A device offline seals through the exit flush.** An unreachable
  `sync_pass` ends at the pull before sealing, so the aged laptop's edit
  was not queued (the first run failed `queued` 0 against 1); the live
  horizon fixture seals it with `flush_on_exit`, as `live_sync`'s replay
  test does.
- **A checkpoint by the default rule, live.** The phone appends and
  passes until the server's newest checkpoint of the note is a new one
  (an observer device reads the log), instead of a policy swap the facade
  does not offer.
- **The toolbox row** names both files in one command
  (`--test live_sync --test live_convergence`); the plan's gate still runs
  each alone, which the row says works.
- **ADR-0039 stays `built: partial`**, not full: no shell renders the
  note (F099, F100). ADR-0027 and ADR-0018 likewise, for the notice no
  shell shows and the shells not syncing. ADR-0016's `built_note` named
  the horizon as F098's and was corrected with the rest, outside the
  plan's list.
- **`doc/security.md` was wrong in a way the plan did not foresee**:
  "Purging a label removes its name ... from history". An account record's
  checkpoint keeps its whole history, so a purged label's old name stays in
  the labels record's history (encrypted on the server, readable on every
  device). The residual now says so; the Follow-up carries it.
- **`differences-from-keep.md`** gains one entry, the copy on the
  horizon, describing ours only (the log records no Keep behaviour for it).
  Label collapse on a duplicate name is concurrency, inside the catch-all,
  and gets none.

**Live results** (backend of this branch on 8102), run twice, plus a
third combined run through the toolbox row's command:

```text
live_sync          5 passed, 0 failed (each run)
live_convergence  14 passed, 0 failed (each run)
  a_pin_on_one_device_while_typing_on_the_other_keeps_both
  lines_added_on_one_device_and_a_line_edited_on_the_other_merge
  the_same_line_typed_on_both_keeps_both_insertions_in_one_order
  a_note_open_on_both_devices_shows_the_others_typing_after_a_pass
  the_same_checklist_item_dragged_on_both_comes_out_once
  different_checklist_items_dragged_on_both_keep_both_moves
  a_repair_an_import_leaves_to_an_open_note_reaches_the_other_device
  labels_created_on_two_devices_with_different_names_both_survive
  labels_created_on_two_devices_with_one_name_resolve_to_one_label
  a_label_renamed_on_two_devices_reads_one_name_on_both
  a_device_renamed_on_one_device_reaches_the_other
  a_fresh_device_finds_the_labels_and_devices_through_the_settings
  a_device_back_after_the_horizon_keeps_its_edit_as_a_copy
  a_device_behind_within_the_horizon_merges_with_no_copy
```

**History-wording grep** over the branch's added lines and untracked
files (`used to|no longer|replaces|previously|was changed`):

```text
+    /// Replaces this document by what [`Document::export_checkpoint_at`]
+    /// one holds a state the note no longer has, and is opened again.
+compact_to(horizon):         a note replaces itself by its checkpoint at
+`compact_due`, and the pass's last step replaces the stored document by
+`compact_to(horizon)`, so deleted text lives on a device no longer than
+is stored, the device replaces its own copy of the note by the same cut,
+history.** Purging a label replaces its entry by a bare `purged` marker, so
```

Each is a runtime action, none narrates a change. `whole-record|whole
record|compare-and-swap|compare and swap|test_live`: nothing.

## Handoff after Phase C

```text
cd core && cargo fmt --check                        clean
cd core && cargo clippy --all-targets -D warnings   clean
cd core && cargo test                               433 passed, 0 failed,
                                                    19 ignored (+14 live)
cargo build --target wasm32 -p keepclone-wasm       builds
cairn arch check                                    10 notices, all "unused"
                                                    (as at baseline)
live_sync, live_convergence (twice)                 5 + 14 passed
docker compose -p keepclone-f098 down -v            removed
cairn adr check                                     no findings
roady task check                                    no findings
grep -c full_history_imports_a_checkpoint_cut...    1
grep -c dragged_on_both_comes_out_once              1
grep loro keepclone-sync/Cargo.toml                 nothing
grep HORIZON keepclone-sync/src | head -1           lib.rs: pub use
                                                    fork::HORIZON_CAUSE
                                                    (definition: pass.rs)
grep ^built: 0040                                   built: partial
git diff --stat backend frontend core/bindings      empty
git diff --stat core/playground                     src/lib.rs (Phase B,
                                                    decision 1)
playground driver (rebuilt, served on :8799)        15 of 15 passed
```

`./gradlew test` not run: `backend/` is untouched.

**The maintainer's answers to the open defaults (2026-09-17)**, recorded
as theirs; the code and docs already do each, so nothing changed:

- *The lowest id survives a duplicate label name*: accepted, since only a
  deterministic tie-break matters.
- *Name matching folds case and ß only*: accepted for now.
- *A note with nothing to lose resets without a copy*: accepted.
- *A losing labels or devices record stays on the server unread*:
  accepted, since it is little data and account deletion will remove
  everything (that feature is being filed for v4 by the maintainer, not
  by this task).

The run was cut off by an API spend limit after `50-result.md` was
written; state was re-established from the tree and this log. The sync
surface section of core `document.md` was checked complete (its three
traps and the section after it in place).
