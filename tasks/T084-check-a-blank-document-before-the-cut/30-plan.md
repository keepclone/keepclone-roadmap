# Plan — T084

## Analysis

Read at 26eabe0, on B118's branch f92ec12 (not merged), and in
loro 1.16.0 (`~/.cargo/registry/src/*/loro{,-internal,-kv-store}-1.16.0`).
Nothing was run.

### Ours

```yaml
horizon.rs:70-79 reaches_cut:
  LoroDoc::decode_import_blob_meta(bytes, true).ok()?   # None if refused
  if mode != ShallowSnapshot || doc.oplog_vv().is_empty() -> Some(true)
  else Some(start_frontiers all held)
map_record.rs:266-274 cuts_where_this_record_starts: the same order,
  then start_frontiers == shallow_since_frontiers
document.rs:620-637 import: reaches_cut None -> MalformedBytes,
  Some(false) -> BehindCut, then LoroDoc::import; its error maps to
  BehindCheckpoint (ImportUpdatesThatDependsOnOutdatedVersion) or
  MalformedBytes (anything else)
document.rs:156-161 opened_over: blank(peer) then import(bytes); every
  from_local and from_checkpoint comes through it
map_record.rs:211-215 from_checkpoint: MapRecord::new then import
B118 (f92ec12) for_editing: blank(peer).import(updates since the root)
  for a full row; for a compacted row blank.import(state at the root)
  and then import(updates since the root) into that no-longer-blank doc
```

### What Loro does with the metadata (the throwaway decode)

```yaml
loro-internal encoding.rs:553-566 decode_import_blob_meta:
  parse_header_and_body(blob, check_checksum)       # envelope checksum
  FastSnapshot -> fast_snapshot.rs:541-567 decode_snapshot_blob_meta:
    _decode_snapshot_meta_partial (:111-134)        # lengths; is_shallow
    LoroDoc::new(); oplog.decode_change_store(bytes.to_vec())
      -> change_store.rs:809 import_all: SSTable import WITH per-block
         checksums (:816-821), vv/frontiers keys, get_change on every
         frontier id (parses those blocks)
    change_num() -> change_store.rs:675: ensure_block_loaded_in_range
      over everything (:1407): every kv block read and every change
      block's header parsed
    greatest timestamp, timestamp of the shallow root
  FastUpdates -> :569-612 decode_updates_blob_meta: decode_updates of
    every change into a throwaway oplog: a full parse, not lazy
loro/src/lib.rs:202 is the only public way to the mode or the start
  frontiers. No public call reads the header or is_shallow alone.
```

### What `LoroDoc::import` checks on its own (the open question)

```yaml
loro.rs:607-667 _import_with: parse_header_and_body(bytes, true)
  (:614): the same envelope checksum
blank doc + FastSnapshot: can_reset_with_snapshot -> decode_snapshot
  (encoding.rs:473-496) -> fast_snapshot.rs:155-276: _decode_snapshot_bytes
  (the same length checks, plus trailing bytes), then the same
  decode_change_store (the same per-block checksums), then the state
  decode. On any error it resets the oplog and state to empty
  (:250-254, :262-270)
FastUpdates: decode_oplog_changes -> the same decode_updates
OutdatedRle / OutdatedSnapshot: refused (encoding.rs:252-254, 480-482),
  as the metadata path refuses them (:560-562)
```

So on a blank document every blob the metadata refuses, `import` also
refuses, with an error that is not
`ImportUpdatesThatDependsOnOutdatedVersion` (only a shallow oplog raises
it): `document.rs` maps it to `MalformedBytes`, and the document is
left blank. Nothing the metadata checks is lost by not asking it.

### Where the second decode is paid

| path | into | double decode today |
| --- | --- | --- |
| every `from_local` / `from_checkpoint` (reopen, `Account::note`, seal, pull, fork, compaction, blob walks, T027's index misses) | blank | snapshot: checksums, every block header, frontier blocks |
| B118 `for_editing`, full row | blank | updates: every change parsed twice |
| B118 `for_editing`, compacted row, first import | blank | snapshot, as above |
| B118 `for_editing`, compacted row, second import | not blank | updates: every change since the root parsed twice |
| a keystroke's delta into the kept copy | not blank | a tiny updates blob |
| `MapRecord::from_checkpoint` (every account-record decode) | blank | snapshot of a small map |

The reorder removes the rows "into blank". The two "not blank" rows
keep their metadata read: this task leaves them (Findings, below).

### Figures to start from

B109: `from_local` of the 200-line note 240 -> 3044 µs over 1,600
keystrokes. B118's log: a reopen 0.8-5.2 ms. T027: about 0.12 ms per
closed note per walk at the account level. The metadata's share of any
of these is unmeasured; step 1 measures it.

## Implementation Strategy

**Ask "is the document blank?" before asking Loro anything.** In
`reaches_cut`, `doc.oplog_vv().is_empty()` answers `Some(true)` first;
only a document that holds history reads the metadata, and the mode and
start-frontier checks follow unchanged. The same reorder in
`cuts_where_this_record_starts`. Two functions, one line moved in each;
their doc comments already say a blank document needs no answer.

**One answer changes, and none of `import`'s.** Today a blank document
given unreadable bytes gets `None` from `reaches_cut`, and `import`
answers `MalformedBytes`. After the reorder `reaches_cut` answers
`Some(true)`, `LoroDoc::import` refuses the bytes, and `import` answers
`MalformedBytes` with the document still blank. That `None` *is* the
throwaway decode, so no reorder that skips it can keep it; what is kept
identical is `Document::import`, `from_local` and `from_checkpoint` in
every case (the table below).

**Rejected on the way:**

| shape | why not |
| --- | --- |
| skip `reaches_cut` in `LoroDocument::import` when blank (`reaches_cut` untouched) | the same behaviour, split across two files: the reason a blank needs no answer lives in `reaches_cut`'s own comment, and it moves the change into `loro/document.rs`, the file B118 rewrites |
| read the mode or `is_shallow` off the header bytes by hand | parses Loro's encoding outside Loro: a format nobody here owns, broken silently by an upgrade |
| `decode_import_blob_meta(bytes, false)` | skips only the envelope checksum, a hash over the bytes; the change store decode stays |
| a trusted `import` for bytes this document just exported (for_editing's second import) | a second import entry point for one caller; B118's and T085's territory (Findings) |
| patch Loro to expose a header-only meta | no Loro patch (Boundaries) |

## The cases (the table the tests pin)

"Today" is read from the source at 26eabe0; step 3 confirms each row at
the base before the change, and a row that answers otherwise at the
base is pinned as it answers there, not as written here.

| # | importing document | bytes | `reaches_cut` today | after | `import` (today = after) |
| --- | --- | --- | --- | --- | --- |
| 1 | blank | a full row (`export_local`) | `Some(true)` | `Some(true)` | `Ok` |
| 2 | blank | a shallow snapshot: a compacted row, a horizon checkpoint | `Some(true)` | `Some(true)` | `Ok` |
| 3 | blank | a delta (B118's updates into blank among them) | `Some(true)` | `Some(true)` | `Ok` |
| 4 | blank | unreadable: garbage, one byte flipped, truncated | `None` | **`Some(true)`** | `Err(MalformedBytes)`, still blank, then opens a good row |
| 5 | holding only a parked (pending) delta: `oplog_vv` empty | a shallow snapshot | `Some(true)` | `Some(true)` | as today |
| 6 | full history | a shallow snapshot cut inside it | `Some(true)` | `Some(true)` | `Ok` |
| 7 | compacted at horizon H | the checkpoint cut at H (its root is the cut) | `Some(true)` | `Some(true)` | `Ok`, nothing applied |
| 8 | behind the cut | a shallow snapshot | `Some(false)` | `Some(false)` | `Err(BehindCut)`, nothing applied |
| 9 | not blank | a delta or a full snapshot | `Some(true)` | `Some(true)` | `Ok` |
| 10 | not blank | unreadable | `None` | `None` | `Err(MalformedBytes)`, nothing applied |
| M1 | blank map record | a cut, a full row | `Some(true)` | `Some(true)` | `Ok` |
| M2 | blank map record | unreadable | `None` | **`Some(true)`** | `Err(MalformedBytes)`, still blank |
| M3 | map record | its own cut | `Some(true)` | `Some(true)` | `Ok`, nothing applied |
| M4 | map record with other history | a cut elsewhere | `Some(false)` | `Some(false)` | `Err(BehindCut)` |

Existing tests already standing for rows (the executor maps the rest):
`a_checkpoint_that_is_no_checkpoint_opens_nothing` (4, garbage),
`full_history_imports_a_checkpoint_cut_at_the_horizon` (6),
`a_device_behind_the_cut_is_refused_the_horizon_checkpoint` (8),
`bytes_that_are_no_delta_are_refused_and_change_nothing` (10),
`bytes_that_are_no_row_of_a_record_are_refused` (M2, on a blank record),
`a_record_holding_other_history_refuses_a_cut_and_takes_its_own_back`
(M3, M4).

## Files to Modify

```yaml
core/crates/keepclone-document/src/loro/horizon.rs:
  reaches_cut: the blank check first; its comment says the blank case
  reads nothing of the blob. A #[cfg(test)] module for T1
core/crates/keepclone-document/src/loro/map_record.rs:
  cuts_where_this_record_starts: the same reorder and T1's twin
core/crates/keepclone-document/tests/sync_surface.rs:
  the note rows of the table that no test covers (T2)
core/crates/keepclone-document/tests/map_record.rs:
  M1-M4 where missing (T2)
core/doc/architecture/document.md:
  "Loro parks a checkpoint cut after missing history as pending": a
  blank document is answered before the metadata is read. A trap of
  its own, binding horizon.rs and map_record.rs: Loro's blob metadata
  is a decode of the blob (a throwaway change store for a snapshot, a
  full parse for updates), so it is read only where the answer needs
  it; and why skipping it on a blank document loses no check
  (LoroDoc::import repeats every one and resets a blank document on
  failure)
core/crates/keepclone-core/tests/keystroke_over_a_session.rs:
  only if step 1 needs a row it does not print (the metadata alone)
```

## Task Checklist

1. **Baseline, before any edit.** Cut the branch after B118 lands. Run
   the core gate's three lines and record the counts. Run the release
   measurement (Definition of done) and record, fresh and shallow, the
   `from_local (a decode)` row at every mark (0 to 1,600 keystrokes),
   and the reopen row of B118's arms. The metadata's share: time the
   metadata read of the same bytes beside `from_local` if the harness
   can reach it, otherwise read it as before minus after in step 5.
2. **No stop rule on the figure.** The reorder lands whatever the share
   is: it is one line, it removes work and it changes no answer
   `import` gives. The figure goes in the log and in the trap.
3. **The tests first** (below), each failing or passing at the base as
   its entry says; confirm the table's "today" column at the base.
4. The two reorders and their comments.
5. The measurement again; before and after side by side in
   `40-log.md`, with the load read beside each run.
6. The docs, then the gate.

## Tests

The claims to prove; the design is the executor's.

```yaml
T1  pin, one decode: reaches_cut on a blank document answers Some(true)
    for bytes Loro's metadata refuses, which it can only do without
    reading them; the twin for cuts_where_this_record_starts. The only
    deterministic witness: no Loro hook counts decodes, and B117's
    note_rows_decoded counts rows, not Loro's work. A unit test on a
    pub(super) function, the first #[cfg(test)] in this crate
    (keepclone-sync's engine.rs and keepclone-core carry the precedent).
    red at the base (None)
    mutation: the metadata read moved back above the blank check - red
T2  pin, same answers: every row of the table through the contract
    (Document::import, from_local, from_checkpoint and MapRecord's):
    the error or outcome, and "nothing applied" / "still blank" where
    the row says so. Rows 4 and M2 also open a good row into the
    refused document afterwards. Green at the base and after
    mutation: the blank check answering Some(true) for every document
    (not only a blank one) - row 8 and M4 red
    mutation: the blank check written as "not blank" - rows 6-9 red
T3  the existing cut, horizon, fork, rebuild and B118
    reopened_for_editing tests pass unchanged
```

Row 4's "still blank" rests on Loro resetting a blank document after a
failed snapshot import (`fast_snapshot.rs:250-254`). No mutation of
ours turns it red; it is there to go red on a Loro upgrade that drops
the reset, which the shortcut relies on.

## Boundaries

- **No message change.** `messages.rs`, the commands, the replies and
  the bindings are untouched.
- **`Document::import`'s answer is identical in every row of the
  table.** `reaches_cut`'s own answer changes in rows 4 and M2 only
  (`None` -> `Some(true)`), and nowhere else.
- **`LoroDocument::import`, `opened_over`, `for_editing` and
  `loro/document.rs` are untouched**: the change is inside the two
  check functions. `cut_before` and `older_prefix` are untouched.
- **The not-blank path keeps its metadata read.** No mode check by
  hand, no trusted import, no `check_checksum: false`.
- **No Loro upgrade, no patched Loro, no new dependency, no `unsafe`.**
- **No wire, row or record-format change**; ADR-0040's horizon and cut
  are unchanged.
- **Not here:** the updates metadata read on a non-blank import
  (B118's second import of a compacted row, the kept copy's keystroke
  deltas), the reopen's own cost (B118's F1, U017), a keystroke's
  snapshot export (T085), how many `from_local` calls run (T027).
  Also untouched: `keepclone-sync`, `keepclone-core/src`,
  `keepclone-storage`, `mobile/`, `frontend/`.

## Definition of done

`<base>` is the commit the branch is cut from, after B118.

```sh
cd core && cargo fmt --check                             # clean
cd core && cargo clippy --all-targets -- -D warnings     # clean
cd core && cargo test                                    # all green; T1, T2 new
cd core && cargo test --release -p keepclone-core \
    --test keystroke_over_a_session -- --ignored --nocapture \
    --test-threads=1        # ran before and after; from_local and reopen
                            # rows side by side in 40-log.md
grep -n "oplog_vv().is_empty()\|decode_import_blob_meta" \
    core/crates/keepclone-document/src/loro/horizon.rs \
    core/crates/keepclone-document/src/loro/map_record.rs
                            # in each file the is_empty line comes first
grep -rn "decode_import_blob_meta" core/crates --include=*.rs
                            # horizon.rs and map_record.rs only
git diff --stat <base> -- core/crates/keepclone-document/src/loro/document.rs \
    core/crates/keepclone-document/src/document.rs \
    core/crates/keepclone-core/src core/crates/keepclone-sync \
    core/crates/keepclone-storage core/bindings core/Cargo.toml \
    core/Cargo.lock mobile frontend                     # empty
cairn context core/crates/keepclone-document/src/loro/horizon.rs
                            # lists the new trap on the metadata read
```

No device step: nothing a shell sees changes but time.

## Risks

- **A malformed blob Loro's import takes but its metadata refuses.**
  Read from the source: none (both parse the same header with the
  checksum, decode the same change store or updates, refuse the same
  outdated modes). T2's row 4 shows it for garbage, a flipped byte and
  a truncation; a blob corrupt inside a valid envelope checksum is
  covered by the reading only, since forging one means re-signing
  Loro's envelope.
- **The share is small.** The change store is imported lazily, so the
  metadata path may cost little for a snapshot. The updates arm (B118's
  full-row `for_editing`) parses every change and is likely the larger
  saving; step 1 shows both.
- **A load-bound host.** Read with the ±30% band B109 used, and repeat
  a run whose arm A moves by more than 10%.

## Findings to file (not this task)

- **A non-blank import of updates parses them twice.** B118's
  `for_editing` imports a compacted row's updates since its root into
  a document that already holds the root's state, so `reaches_cut`
  reads the metadata, a full parse of every change since the root,
  before the import parses them again: once per reopen of a compacted
  note. The kept copy's keystroke delta pays the same on a tiny blob.
  Loro exposes the mode only through that full read. Candidate homes:
  T085 or a task of its own.
