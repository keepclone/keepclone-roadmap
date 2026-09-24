# Plan — B109

Core only. The work is a measurement first and a fix second. The
measurement decides which fix applies, and each candidate's fix is
written out below, so the executor does not have to stop and ask.
**No message changes.** `Command`, `Reply` and `CoreEvent` stay as
they are, the bindings are not regenerated, and the golden-path
fixture does not move. The one case where the executor stops is a
cause that is not on the candidate list (Checklist step 3).

Defaults marked **V1..V6** are open to the maintainer's veto before
`ready`.

## Analysis

### One keystroke, end to end (at 6718c10)

```yaml
bridge:        Command::Edit { note_id, operation: InsertText, view }
               -> Application::dispatch -> moves_the_account
               -> write_and_follow                  application.rs:220
write():       refused_in_the_trash -> Account::note -> session.note()
               (the whole Note: lines, newline_keys, meta; B087)
edit():        absorb_unseen (drains the text-change sink)
               view_log.holds/rebased (capped at KEPT = 64)
                                                    application/editor.rs:142
               Account::edit_note                   account/notes.rs:351
                 session.insert_text -> type_in (the typing step,
                 begin_undo_group once a second)    session.rs:155
                 editor::insert_text: Body::read twice (check_range,
                 writable), insert_pieces, commit   editor/text.rs:31
                 engine.write_note -> write_all -> merge_edit
                                                    engine.rs:507, :945
                   cadence_millis: reads the settings row
                   store::record: reads the note's row, document blob
                   included
                   kept.take: byte-compares the row with the kept copy
                   session.export_delta(kept.version())
                   kept.import(delta)  (a Loro import, with diff calc)
                   record.document = kept.to_local()
                     -> export_local -> ExportMode::Snapshot
                        (the WHOLE document, every change since the
                        last compaction)                 records.rs:59,
                                                    loro/document.rs:584
                   store::save_record (the whole blob, into the -wal)
               account_for: take_text_changes, log rebase/absorb
               edited(): note_history (can_undo/can_redo)
follow:        reproject: for every open view, project() -> notes()
                 record_ids = records_of_type: every note row,
                 document column included, ids kept
                 note(id) for each: open note from the session, every
                 other one decoded from its row          application.rs:314
               NoteChanged for the open note
               restate -> Account::status -> engine.status (outbox)
                 + owes_edits -> records_owing: every owing row,
                 document column included       application/sync.rs:352
shell after:   NoteChanged -> Command::Note (read_note: the whole Note)
               and HoldCaret per keystroke (open_note_editor.dart:494)
```

There is **no per-keystroke log row**. The brief's "op-log row per
keystroke" does not exist. The keystroke rewrites the whole snapshot
into `sync_records.document`. "The checkpoint at every sync pass" is
SQLite's write-ahead-log `TRUNCATE` (`storage.md`, "What a keystroke
waits for"). It is not a Loro checkpoint.

### What the pass does and does not reset

On the phone the pass runs every 5 s while the note is open
(`application/sync.rs:24`), and the maintainer saw the growth there.
So **anything a pass resets is not the phone's cause**:

- reset by a pass: the `-wal` (truncated) and the seal (`due_at`). The
  seal rewrites the row, so the next keystroke decodes it once
  (`documents_decoded`).
- **not** reset: the history the open note holds. `compact.rs:28`
  skips every open record, so the row, the kept copy and the session
  document all keep every change since the last compaction until the
  note is closed and a later pass compacts it. The undo stack, the
  held anchors and the session's Loro document are not reset either.

### Where Loro walks retained history (loro-internal 1.16.0)

- `encoding/fast_snapshot.rs:292-299`: `ExportMode::Snapshot` on a
  **shallow** document (one opened from a checkpoint, or compacted) goes
  to `export_shallow_snapshot_inner`, marked `TODO: PERF`. That function
  (`encoding/shallow_snapshot.rs:339`) re-encodes every change since the
  shallow root through `export_change_store_from`, whose own comment
  says it parses and re-encodes the blocks (`oplog/change_store.rs:227`).
  Past 256 ops it also clones the state kv as an overlay. The cost is
  linear in the ops since the root, **on every keystroke**.
- `diff_calc.rs:1678-1681`: a rich-text diff computed in CRDT mode
  rebuilds a full tracker whenever `!oplog.shallow_since_vv().is_empty()`,
  replaying the retained history. The kept copy's `import` is where that
  would run. Whether an in-order local delta takes the Linear mode
  (no tracker) or not is not settled by reading; the stage split below
  settles it.
- A non-shallow document's full snapshot reuses its encoded blocks
  (`loro-kv-store mem_store.rs` `export_with_encoded_block`). It is
  linear in bytes, but cheap per byte.
- The undo manager has `max_stack_size = usize::MAX` (`undo.rs:519`),
  so the stack grows by one entry per typing step (1 s). A push is
  O(1); the stack's size shows as memory.

A note on the phone is usually shallow: every note older than a
compaction, and every note pulled from another device. B087's scratch
note was probably a fresh one, and it still grew, so the non-shallow
path may have a slope of its own. That is why both starts are
measured.

### The candidates, their growth, and how each is told apart

| # | candidate | grows with | reset by | told apart by |
| --- | --- | --- | --- | --- |
| H1 | the store makes Loro walk the history: the kept copy's import and the whole-snapshot export | ops retained since the stored document's root (since the last compaction, the typing before this session included) | neither a pass nor a reopen; only a compaction after close | the stage split puts the growth in `merge_edit`; the slope is steeper on a shallow start; after a reopen the cost stays where it was; a note typed into in an earlier session starts higher |
| H2 | the row's bytes: read about 4 times and written once per keystroke | stored bytes, about 2.67 B per typed character (T053) | nothing | the stage split puts it in the SQLite reads and writes, not in Loro; expected slope under 0.1 µs a keystroke, so it is likely a minor part |
| H3 | the note's length: Body::read x2, the trash check's Note, the open card in reproject, the shell's Note read | characters in the body, not ops | nothing | typing that nets to zero (insert then delete) stays flat; a note opened already 1,600 characters longer costs the same at its first keystroke |
| H4 | session state: the undo stack, the typing step, the text-change sink, the view log | typing steps (undo), or nothing (sink and log are drained or capped) | close and reopen | after a reopen at N the cost drops back to the N=0 figure |
| H4a | held anchors (T043) | HoldCaret calls since open | close and reopen | the arm without HoldCaret matches the arm with it |
| H5 | the `-wal` between truncations | pages written since the last pass | a pass | the arm with a pass every 400 keystrokes saws back to the baseline; this cannot be the phone's cause |
| H6 | the pass itself: the seal, and the one decode after it | the open note's retained history | nothing while open | the pass and the first keystroke after it are timed apart from the rest; a keystroke waiting behind a pass is the phone's felt lag, not the per-keystroke slope |

**Ranked suspicion: H1, then H3 and H2 (small), then H4.** H4a, H5
and H6 are unlikely as the per-keystroke cause. H1 is the only
candidate that is linear in ops, survives the 5-second pass, and has a
per-op cost of about a microsecond. The expected constant (about
1.3 ms) is mostly the reprojection over every note. That is `T040`'s.

## Implementation Strategy

### 1. The measurement (V1)

**V1**: a new ignored test file,
`core/crates/keepclone-core/tests/keystroke_over_a_session.rs`. It
drives `Application::dispatch` the way the phone does: a notes-list
view open, the note open, and for each keystroke a `Note` read, then
`Edit` (a one-character `InsertText`), then `HoldCaret`. It uses the
facade's existing test support (a fake server, a manual clock that
advances about 150 ms a keystroke, so the typing step behaves as it
does under a person). It is release, `--test-threads=1`, and has a
`doc/toolbox.md` row beside `editor_write_cost`'s. It prints and
asserts nothing.

Per arm, it reports the median `Edit` time of a window of about 50
keystrokes at N = 0, 400, 800, 1200 and 1600, and the slope in µs per
keystroke. The arms, and the claim each one settles:

```yaml
A  fresh note, no pass:              reproduces B087 (slope ~2.9 us)
B  A + a SyncPass every 400:         whether a pass resets any of it
                                     (H5); the pass and the keystroke
                                     after it timed on their own (H6)
C  A + close and reopen every 400:   whether it is session state (H4)
                                     or the document's history (H1)
D  A on a shallow start (the note
   compacted, or pulled from a
   second device's checkpoint,
   before it is opened):             H1's shallow path; the phone's case
E  A with insert/delete pairs:       note length (H3) against op count
F  A without HoldCaret:              the anchors (H4a, T043)
G  A with no view open:              what reproject's reads add
```

A stage split attributes the slope among the session's op, the store
(`merge_edit`: its import, the `to_local` export, the SQLite read and
write), the follow (`reproject`, `restate`) and the shell's reads. The
split can be taken below the facade (the `keepclone-sync` crate's
`Session` plus `SyncEngine::write_note`, as `editor_write_cost.rs`
already does) where the facade's private steps cannot be timed. **The
numbers go in `40-log.md`** as tables, one per arm, with the build and
the host. The page for the cause gets the before and after figures.

**The target directory.** Both warm cargo targets are shared between
agents. Run cargo against the target directory the lead assigns, and
never one that another running agent holds. Touch the sources the run
depends on before the gate and the measurement: a shared target can
serve a binary built in another worktree.

### 2. The fix, by cause

| cause | the fix | cost |
| --- | --- | --- |
| H1, and H2 if it matters | **V2 — the keystroke stores its delta, not the document.** An append-only per-record journal table (`sync_record_journal`: record id, position, delta bytes). It is written in the keystroke's own transaction, so ADR-0016's *no edit stays only in memory* still holds. `store::record` (the one reader every writer goes through) folds the journal into `document` before it answers, and the folded row is written back by the pass (before it seals), by `close`, and by every other row writer. So none of them can forget to. The kept copy is keyed by (row bytes, journal length). A keystroke is then one `export_delta` since the previous keystroke and one INSERT, whatever the history. The fold costs one decode, one import per journal row and one export, once a pass and not once a keystroke. | A migration through the one list (`storage.md`, "The schema grows through one list"). `store.rs` and `engine.rs`. `keystrokes.rs` gains the journal case for each of the seven writers. `sync.md` and `storage.md`. About 2–3 days. The risk is a writer that reads `document` bypassing `store::record`; grep for `document` reads in `keepclone-sync/src` and route each one. |
| H2 alone (the reads, not the write) | **V3**: `records_of_type` answers ids without the `document` column (a `record_ids_of_type` query); `owes_edits` asks `EXISTS` rather than loading `records_owing`. | Small: `store.rs`, `engine.rs`, no schema change. |
| H3 | No fix here. The figure is recorded; the length terms are `T072`'s and `T068`'s territory. | None. |
| H4 (undo stack) | **V4**: cap Loro's undo depth (`UndoManager::set_max_undo_steps`) at 1,000 steps, about 17 minutes of continuous typing at one step a second. | One line in `loro/document.rs` `undo_manager`, a test, and the Undo section of `document.md`. The veto point: it changes how far back undo reaches. |
| H4a (anchors) | **V5**: `HoldCaret` on a note drops that note's previous held anchor, because the shell holds one per note (`open_note_editor.dart:122`). A token held before the newest one answers `NoSuchAnchor`, which is documented in `application-api.md`. `T043` is closed by this task, with its thousand-holds test written here. | Small: `application/editor.rs`, a test, a doc paragraph. No message change. |
| H5 | No fix. The pass resets it, so it is not the phone's cause. The figure is recorded. | None. |
| H6 | Out of this task. The figure is recorded, and a follow-up task is filed if the pass is felt. | None. |

Where two causes share the slope, each is fixed by its own row, in
the table's order, and the measurement is re-run after each fix.

**Rejected on the way.** Writing the row only at the pass or at close
keeps edits in memory, which ADR-0016 forbids. Compacting the open
note would drop the undo stack (`compact.rs`'s rule). Keeping the kept
copy detached from its state makes the export check the document out,
which walks history again. Upgrading Loro is not in scope: 1.16.0 is
pinned, and the shallow export still says `TODO: PERF` there.

### 3. The regression guard (V6)

A test in the ordinary `cargo test` run. It fails if the median cost
of a window of keystrokes around the 1,600th is more than **k = 2**
times the median of the first window, in the same test and on the same
note. It uses the start the measurement named as the cause (for H1,
the shallow start).

Why k = 2. After the fix the expected ratio is at most about 1.3: only
the length term H3 is left, and 1,600 characters on the 200-line note
is at most about a 30% longer body. Before the fix the measured ratio
is 4.6. Two sits between them with margin on both sides for a debug
build and a loaded test runner, and medians over windows keep one
slow keystroke from deciding it.

The guard has to stay quick in debug (**under 10 s**). If the facade
path is too slow in debug, it drives the layer the cause lives in
(`Session` plus `SyncEngine::write_note`) with the same ratio. Where
the cause has a deterministic proxy, it pins the proxy as well, for
example the bytes a keystroke writes staying constant under V2, in the
style of `documents_decoded`.

### 4. The doc

The page is the one for the cause:

- H1 or H2: `core/doc/architecture/sync.md`, beside "An open record's
  document is kept decoded between keystrokes", and the figures in
  `storage.md` "What a keystroke waits for".
- H4 or H4a: `document.md` (Undo, or Anchors) and `application-api.md`.

Give it a heading stating the claim, a `trap:` block binding the files
of the cause (for H1: `engine.rs`, `records.rs`, `store.rs`), then the
prose, including what a keystroke costs at N = 0 and N = 1,600 before
and after. Write it as the target, with no "used to" wording.

## Files to Modify

```yaml
core/crates/keepclone-core/tests/keystroke_over_a_session.rs (new):
  the measurement (ignored) and, if it drives the facade, the guard
core/crates/keepclone-sync/tests/editor_write_cost.rs or keystrokes.rs:
  the stage split / the guard below the facade, if V6 goes there
doc/toolbox.md:                  the measurement's row
40-log.md (store):               every arm's numbers
by cause (the table above):
  H1/H2  keepclone-storage/src/migrations.rs, keepclone-sync/src/store.rs,
         engine.rs (merge_edit, write_all, close, seal_open_records),
         pass.rs if the fold is its first step, tests/keystrokes.rs
  H2     keepclone-sync/src/store.rs, engine.rs (record_ids, owes_edits)
  H4     keepclone-document/src/loro/document.rs (undo_manager)
  H4a    keepclone-core/src/application/editor.rs (hold_caret)
core/doc/architecture/<page for the cause>.md:  the section and the trap
```

## Task Checklist

1. Record the baseline: `cargo test` pass/ignored counts, and `git
   diff --stat` empty.
2. Write the measurement (arms A to G and the stage split). Run it in
   release, `--test-threads=1`, and put the tables in `40-log.md`.
3. Name the cause from the table. If the growth is in none of H1 to H6,
   stop, write the figures and the split into the log, and report. That
   is the one stop in this plan.
4. Apply that cause's fix. Re-run the measurement and log the after
   figures. The per-keystroke slope in the arm that showed it must be
   flat or clearly lower, with the number.
5. Write the guard (V6). Check it fails on the code from before the fix
   (a scripted revert of the fix, then restore), and log that it went
   red.
6. If T043's anchors were the cause, close T043 through this task (the
   result says so). Otherwise add a line to T043's description giving
   the measured figure, and leave it open.
7. Write the doc section and the toolbox row.
8. Run the gate, then write `50-result.md` with the figures before and
   after.

## Boundaries

- **Nothing in the shell.** `mobile/`, `frontend/` and
  `core/bindings/` stay untouched. `application/messages.rs` is not
  edited, and no `Command`, `Reply` or `CoreEvent` changes. V5 changes
  what an old anchor token answers, not the vocabulary.
- **No change to the wire.** The sealed deltas, the checkpoints, the
  envelope and what a push carries stay the same (ADR-0040). The
  journal (V2) is device-local, and a seal folds it before it builds
  its document.
- **ADR-0016's rule stands.** Every keystroke is committed in its own
  transaction. No keystroke is batched in memory until the pass or the
  close.
- **An open note is never compacted** (`compact.rs`). The undo stack
  depends on it.
- The kept copy's rule (keyed by what the row holds, never
  invalidated by a call; `sync.md`) is kept. V2 extends the key and
  does not replace the rule.
- **T053's accounting stays T053's.** No byte-size work, and no
  horizon or compaction policy change. **T040's** constant cost of
  `reproject` and `restate` over many notes stays T040's. This task
  only removes what grows. `T045`'s view log and `T072`'s
  `show_checkboxes` stay untouched.
- Loro stays at 1.16.0.

## Definition of done

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings   # clean
cd core && cargo test          # green; passed = baseline + new tests,
                               # ignored = baseline + the measurement
cd core && cargo test --release -p keepclone-core \
    --test keystroke_over_a_session -- --ignored --nocapture \
    --test-threads=1           # runs; its numbers are in 40-log.md
grep -n "keystroke_over_a_session" doc/toolbox.md   # the row
git diff --stat -- mobile frontend core/bindings \
    core/crates/keepclone-core/src/application/messages.rs   # empty
```

Also:

- the guard shown red against the code from before the fix (the log
  says so);
- the page section with its `trap:` block, and
  `cairn context <a file of the cause>` listing it.

## Risks

- **The cause is Loro's and V2 is the only way around it.** V2 is the
  biggest change here. If the maintainer vetoes it, the fallback is to
  record the figures and file the Loro issue, and the Goal's second
  branch (why the growth is fixed, and how large) is what closes the
  task.
- **Scratch and real disagree.** B087's number is from a fresh note.
  If arm A is flat and only D grows, the phone's case is D, and the
  guard uses D.
- **A timing guard that flakes** in a loaded `cargo test`. Windowed
  medians and k = 2 are the defence. If it flakes anyway, the
  deterministic proxy carries the guard and the ratio is loosened, with
  the reason logged.
- **V2's fold is missed by a writer** that reads `document` directly.
  That shows as a `keystrokes.rs` writer test losing an edit, which is
  why each of the seven gets a journal case.
- **A pass-side stall (H6) is what the phone feels**, not the slope. The
  measurement times it separately, so the result says which one it
  was.
