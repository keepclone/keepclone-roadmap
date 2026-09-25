# Plan — B118

## Analysis

This was read at f39b230 and in loro 1.16.0 (`Cargo.lock`; the sources
are in `~/.cargo/registry/src/*/loro-internal-1.16.0`). Nothing was run.
The figures are B109's.

### What a reopen builds (ours)

```yaml
Account::open_note            notes.rs:290-297
  stored_note -> engine.read_note -> RecordDocument::from_local
  LoroDocument::from_local    loro/document.rs:612-618 -> opened_over
  opened_over                 :156-161  blank(peer), import(row), then
                                        the undo manager (the trap
                                        "An undo stack may not outlive
                                        the history it stands on")
  import                      :620-637  horizon::reaches_cut, then
                                        LoroDoc::import
  open_session                notes.rs:539-547  Session + watch +
                                        engine.open; the reset path of
                                        refresh_open_note (:473-478)
                                        comes through it too
first keystroke after it
  merge_edit                  engine.rs:1031-1035  the slot is empty
                                        (close forgot it, :573-579), so
                                        the row is decoded again as the
                                        kept copy, by the same from_local
every keystroke               session op -> export_delta(kept.version)
                              -> kept.import -> kept.to_local (full
                              snapshot, :1047) -> save_record
the row                       ExportMode::Snapshot (document.rs:121,
                              607-610): every change since the last
                              compaction
compaction                    compact.rs:22-48: a note owing it (a
                              checkpoint was sealed), idle (not open,
                              no outbox row, not quarantined), cut at
                              now - 90 days (pass.rs:75). Nothing
                              inside the horizon is ever cut
```

### What Loro does with it

```yaml
blank doc + FastSnapshot   loro.rs:643-650: can_reset_with_snapshot
                           (:533, oplog empty) takes decode_snapshot.
                           A non-empty doc would take the updates
                           path (:651-655) instead
decode_snapshot_inner      fast_snapshot.rs:164-276
  change store             :208 -> :278-283 -> change_store.rs:809
                           import_all: the blocks go into the external
                           kv still encoded; the DAG is only told the
                           version (loro_dag.rs:631, unparsed_vv)
  container state          :212 state.store.decode(bytes): wrappers
                           over bytes, decoded when first touched
on demand afterwards       get_parsed_block change_store.rs:1351,
                           ensure_block_loaded_in_range :1407 ("TODO:
                           PERF: This method feels slow"), called by
                           iter_blocks :511 on every export of updates
                           (:718 export_blocks_from); lazy DAG nodes
                           loro_dag.rs:453, :599
typing on this device      insert_change change_store.rs:970-1034:
                           parsed blocks in mem_parsed_kv, DAG nodes
                           built, state applied op by op: none of the
                           lazy form
```

### Which term grows with what

| term | grows with | evidence |
| --- | --- | --- |
| history in the snapshot-decoded form, touched per keystroke and per read | keystrokes held since the reopen, in C only | A and C hold the same changes and text at N = 1600. A is flat (0.026 µs/ks, read 202 -> 197) and C grows (0.798, read 205 -> 412). They differ only in the form |
| the row decode at open (`from_local`) | changes held, not bytes | 240 -> 3044 µs over 1,600 keystrokes while the bytes grew 7% (B109) |
| kept copy's full-snapshot export | the row's size, in every arm | 0.11-0.16 µs/ks, arms A and C alike (B109): the residual, not this task |
| reads (`to_delta`, 200 `get_cursor`s) | text length | the same in both arms. The body grows 18%. It is the constant |
| undo manager | nothing | O(1) per commit (`undo.rs:538-596`), stack capped, emptied by a reopen |
| diff per edit | nothing in the local form | the kept copy's delta imports on the linear path (`diff_calc.rs:96-101`). B109: 32 -> 37 µs |

Which lazy structure a keystroke touches is not settled by reading.
The candidates:

- H1a: the change blocks. Every `export_delta` of the session goes
  through `iter_blocks` -> `ensure_block_loaded_in_range`.
- H1b: the unparsed DAG.
- H1c: the lazily decoded state.

Checklist step 1 names it. The candidate does not depend on which
one it is. It removes the form, and so all three.

### The shallow question (option a), answered from the source

A shallow Loro document refuses a change whose dependencies lie
before its root (`loro_dag.rs:796-835`, via `oplog.rs:276`). That
surfaces as `ImportUpdatesThatDependsOnOutdatedVersion`, which
`document.rs:628-629` maps to `BehindCheckpoint`. A session cut at
the frontier would therefore refuse the delta of any device that
edited against a version older than the reopen. The row would still
merge it, but the only way to bring the session up to date is the
reset path, which drops the undo stack and the anchors (`notes.rs:473`).
In a two-device account that happens whenever the devices edit the
same note concurrently, not only for stragglers.

## Implementation Strategy

**Open a note for editing, not for reading.** When a shell opens a
note, the session's document holds the row's full history, as today.
The changes come in the way typing leaves them: as updates, which
Loro parses into blocks in memory and applies to a state it builds.
They do not come through the snapshot fast path.

- **A full row.** Decode the row as today. Export its updates from the
  empty version, and import them into a blank document on the same
  peer.
- **A compacted (shallow) row.** First take its state at its own root
  (the shallow root, `shallow_since_frontiers`), carrying no changes,
  then import its updates since that root. The dependencies of those
  updates are the root itself, which Loro accepts
  (`loro_dag.rs:796-835`).
- **The undo manager** is installed after the last import, as
  `opened_over` does and the trap requires.
- **The stamp, the token counter and the peer** carry over the way
  `reopened_as_self` carries them.

It is one inherent method on `LoroDocument`, named `for_editing`,
taking the decoded document and answering the document opened for
editing. `open_session` calls it, so `open_note` and the reset path
both get it.

**The kept copy.** `merge_edit` decodes an open record's row for
editing too (through `for_editing` on the note arm), but only if step
1's split shows one of its steps growing by more than 0.05 µs/ks in
the snapshot-decoded form. If none does, the kept copy keeps the
lazy decode, and the log records the figures.

**Every other reader keeps the lazy decode**: reproject, the seal,
the blob walks, compaction, fetch, fork and rebuild. The lazy form is
right for a document that is read once, and T027/T040's per-keystroke
constant decodes every closed note.

**Why this and not the others:**

| option | cost | what it breaks | verdict |
| --- | --- | --- | --- |
| (e) open for editing | reopen: parse plus apply, about 2-3x today's decode (to be measured) | nothing: full history, same row, same wire | **recommended** |
| (a) session from a shallow snapshot at the frontier | a shallow export at every open, plus a fallback | a concurrent delta from before the reopen is refused (above), and the fallback resets the editor. The kept copy stays lazy. `export(Snapshot)` of a shallow doc re-derives the shallow snapshot on every call (`fast_snapshot.rs:291-297`) | rejected |
| (b) cut at close | none | nothing is older than the horizon to cut, and a cut nearer breaks ADR-0040 | rejected: no effect |
| (c) `compact_change_store` between keystrokes | per keystroke | it encodes the parsed ops into the kv and frees them (`loro/src/lib.rs:1266-1270`), which is the form that grows | rejected: the wrong direction |
| (d) accept and document | none | Keep never slows across days | only by stop rule S2 |

**Message change: no.** `messages.rs`, the commands and the replies
are untouched.

**Wire or record-format change: no.** The row is still
`ExportMode::Snapshot` (shallow at its own root for a compacted note).
Deltas and checkpoints are unchanged, and no cut is introduced. A cut
is a wire concept already (`sync.md` "cuts", `cuts_history`), and this
task does not use one.

**Stop rules.** Hitting one is a return to the lead, never a
different shape.

- **S1.** The split finds no document step, in the session or the kept
  copy, that grows in the snapshot-decoded form and stays flat in the
  typed form. The growth is above the document, and (e) does not
  apply.
- **S2.** The prototype of the editing form still grows on the named
  step. The cost is Loro's per change in any form, and the last
  acceptance criterion of `10-description.md` (a trap and a finding)
  needs the maintainer.
- **S3.** A compacted row cannot be opened for editing with the same
  value, version and shallow root, still merging a delta from inside
  the horizon. The editing form is not to fall back to the lazy
  decode for shallow rows silently.
- **S4.** The reopen, or the first Edit after it, exceeds 2x today's
  at N = 1200 in release.

## Files to Modify

```yaml
core/crates/keepclone-document/src/loro/document.rs:
  LoroDocument::for_editing (full and shallow rows, undo after the
  last import)
core/crates/keepclone-core/src/account/notes.rs:
  open_session opens the note for editing; it becomes fallible, and
  the reset path in refresh_open_note keeps its "a note that fails is
  passed over" rule
core/crates/keepclone-sync/src/engine.rs:
  only under the kept-copy rule: merge_edit's decode of an open
  record's row, for editing
core/crates/keepclone-sync/src/records.rs:
  only under the same rule: the note arm's for_editing
core/crates/keepclone-document/tests/:
  the form pin, the shallow reopen, the undo over a reopened checklist
core/crates/keepclone-core/tests/keystroke_over_a_session.rs:
  the split (step 1), the arm for a note compacted past the horizon
  and then reopened, the guard
core/crates/keepclone-core/tests/application_sync.rs (or
  account_sync.rs, where the two-device reopen case fits):
  convergence across a reopen
core/doc/architecture/document.md:
  a trap on the reopen (the form, not the amount), and the
  sync-surface table's from_local / for_editing rows
doc/toolbox.md:
  the keystroke_over_a_session row (:303), if arms or columns change
```

## Task Checklist

1. **Baseline.** Cut the branch after B117 lands and run the core
   gate's three lines. Record the counts in `40-log.md`, and run the
   release measurement at the branch point.
2. **The split, before any change.** Extend the Loro-level arm and the
   account level to the same history at the same N, held three ways:
   typed in this session, reopened by `from_local`, and reopened in a
   scratch prototype of the editing form. Time per keystroke:
   - the session's op
   - `export_delta`
   - the kept copy's import and export
   - the reads of `note()` apart: lines, the newline keys,
     `updated_at`, the title with the registers and sets
   - the open, and the first Edit after it

   Name the step that grows (H1a/b/c, or another), and apply S1, S2
   and S4. Decide the kept-copy rule from these figures. Record it all
   in `40-log.md`.
3. **The tests below, written first.** Each fails at the branch point
   as its entry says.
4. `LoroDocument::for_editing` for a full row, then a shallow one
   (S3). Then `open_session`, then the kept copy if the rule says so.
5. The guard, and the release measurement with arms A, C, D, G and
   the new compacted-then-reopened arm. Record before and after beside
   B109's table.
6. The docs and the gate.

## Tests

These are the claims to prove. The design of each test is the
executor's, and each entry names the mutation that must turn it red.

```yaml
T1  guard: on the account level in memory, one note (B109's A0
    setup), closed and reopened every 400 keystrokes over 1,650, the
    edit plus the note read at N = 1600 costs at most 1.3x the same
    note never closed, at the same N in the same test. It must be red
    at the branch point; the log records the base ratio and the debug
    run time. If the base is under 1.5x or the run takes over 20 s in
    debug, T1 is #[ignore]d with that reason and T2 carries the gate
    (B117's T7 rule).
    mutation: open_session back to the lazy decode
T2  pin: a note opened for editing holds its history the way the same
    history typed on this device does, by a figure Loro reports of the
    form step 1 named (the change store's encoded size, the parsed DAG
    nodes, or what that step shows), and from_local does not
    mutation: for_editing importing the row as a snapshot again
T3  convergence across a reopen: device B edits the note offline
    against version V; device A closes and reopens it after V, then
    types; B's delta arrives by a pass into A's open session and is
    applied, with no BehindCut, BehindCheckpoint, copy or reset, and
    both devices read the same note
    mutation: for_editing cutting at the frontier (option a) - red
T4  a delta from behind the horizon is still refused as today; the
    existing BehindCut, fork and horizon tests pass unchanged
    (a_horizon_checkpoint_merges_a_delta_written_inside_the_horizon,
    full_history_imports_a_checkpoint_cut_at_the_horizon among them)
T5  a compacted row opened for editing: same value, version,
    shallow_since_frontiers and updated_at as from_local of the same
    row; its export_local is shallow at the same root; it merges a
    delta written inside the horizon
    mutation: the updates imported without the root state first (they
    park as pending) - red
T6  undo in a reopened session: a checklist with marks, reopened for
    editing, typed into, undone. It takes back only this session's
    typing, and the process does not abort (the trap's case)
    mutation: the undo manager installed before the last import
T7  every operation is still stored before the editor answers
    (ADR-0016's revision): the existing edit/close/restart tests pass
    unchanged
```

## Boundaries

- **The row is not touched**: its format (`ExportMode::Snapshot`, or
  shallow at its own root), its history to the horizon (ADR-0040),
  and the cadence. `compact.rs` and `horizon.rs` are unchanged, and
  nothing cuts at open or at close.
- **The session keeps the full history.** No shallow session, no cut
  at the frontier, no fallback that resets the editor.
- **`from_local` stays the lazy decode for every reader** but the one
  or two named: reproject, the seal, blob walks, compaction, fetch,
  fork, rebuild. `RecordDocument::from_local`'s meaning is unchanged.
- **The `Document` and `SyncSurface` traits are unchanged**:
  `for_editing` is inherent on `LoroDocument`, and on the note arm if
  the kept copy takes it.
- **The trap order holds**: the undo manager goes over the document
  only after its last import (`opened_over`'s rule).
- **`merge_edit`'s logic** (take, keep, the early return) is
  unchanged. At most its decode of an open record changes, and only
  under the kept-copy rule.
- **B117's counts hold**: a decode `for_editing` makes goes through
  B117's counting decode function, and B117's tests keep their
  figures, or the log says why a figure moved.
- **No Loro upgrade, no patched Loro, no `compact_change_store`, no
  `unsafe`.**
- **Not here:** the reopen's own linear cost (F1), the meta decode in
  `reaches_cut` (F2), a compacted note's per-keystroke shallow export
  (F3), the store's snapshot export residual (T053), and T027, T040,
  T055. Also untouched: `messages.rs`, the bindings, `mobile/`,
  `frontend/`, `keepclone-storage`, the schema.

## Definition of done

`<base>` is the commit the branch is cut from, after B117.

```sh
cd core && cargo fmt --check                             # clean
cd core && cargo clippy --all-targets -- -D warnings     # clean
cd core && cargo test                                    # all green;
                                         # T2-T7 new or unchanged, T1 per its rule
cd core && cargo test --release -p keepclone-core \
    --test keystroke_over_a_session -- --ignored --nocapture \
    --test-threads=1                     # ran; before/after in 40-log.md,
                                         # the target and bounds read off it
grep -n "for_editing" core/crates/keepclone-core/src/account/notes.rs
                                         # open_session calls it
git diff --stat <base> -- core/crates/keepclone-core/src/application/messages.rs \
    core/bindings core/crates/keepclone-storage mobile frontend    # empty
git diff --stat <base> -- core/crates/keepclone-document/src/loro/horizon.rs \
    core/crates/keepclone-sync/src/compact.rs \
    core/crates/keepclone-document/src/document.rs                  # empty
grep -rn "compact_change_store" core/crates              # nothing
cairn context core/crates/keepclone-document/src/loro/document.rs
                                         # lists the new trap on the reopen
```

The target and the bounds are in `10-description.md` ("The target").
If one is missed, the log names the term in the way and the stop rule
it hit.

## Risks

- **The reopen gets slower.** The editing form parses every change and
  applies it; with two peers' concurrent history, Loro builds the text
  tracker once. S4 bounds it, and the figure is recorded either way.
- **Memory.** Parsed changes take more memory than encoded blocks. It
  is one open note (two, with the kept copy); the log records the
  size step 2 sees.
- **The shallow two-step.** Whether Loro's state-only export at a
  document's own root, followed by the updates since that root,
  reproduces a compacted row exactly is read from the source, not
  run. S3 and T5 are what show it.
- **The kept copy's first export after an editing-form decode
  re-encodes every block once** (they are unflushed,
  `change_store.rs:905`). That lands on the first keystroke after a
  reopen, and step 2 measures it.
- **A load-bound host.** Read with the ±30% band B109 used, and repeat
  a run whose arm A moves by more than 10%.
