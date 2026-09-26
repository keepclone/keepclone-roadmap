# Plan: B050

## Analysis

The description's two sections, "Which imports can answer pending" and
"Why a local edit's import cannot wait", are the analysis. They are
reasoned from the code and from Loro's source. **No test was run in
preparation**, because both warm cargo targets were busy. What that
leaves unconfirmed is how the reproduction is built, not the argument
(see Risks).

Where the argument does not need repeating, the facts are these:

```yaml
seal and compaction cover every pulled waiting case:
  seal.rs:387-394 frozen = is_waiting || is_quarantined, read by
    kind_for (:366), the full-account fold (:118) and, through kind_for,
    seal_carried_cut (:237)
  store.rs:160-173 records_to_compact excludes a record with any
    sync_waiting row; compact.rs:28 also skips open, queued and held
  apply.rs:496 has_checkpoint only when the checkpoint did not wait
  the residue of a partly applied row is the whole sealed row, keyed by
  record_id, so both readers see it
merge_edit today (engine.rs:1185-1205):
  taken copy or decode -> export_delta(stored.version) -> import
  -> `!applied` returns Ok(false), dropping the taken copy
  -> otherwise held_as, to_local, save, keep
  `pending` is never read; the comment at :1194-1198 says the copy is
  dropped because a pending delta may sit in it
```

## Implementation Strategy

**Refuse, do not keep.** In `merge_edit`, an import that answers
`pending` returns `DocumentError::Refused` (through
`SyncError::LocalDocument`) before the `applied` check. The write's
transaction rolls back (`write_all`, `write_note_with_blob`,
`write_note_removing_blob`, `write_copy_onto_note` each run inside
`storage.transaction`), and the slot stays empty because `take` already
emptied it. The early return for `!applied` stays as it is: after this
change it means "nothing applied, nothing waits", and whether it puts the
copy back is B136's decision.

**Write the argument down once**, as a trap in `sync.md`, and point
`merge_edit`'s doc comment at it.

Shapes rejected on the way:

```yaml
keep a local edit's waiting part in sync_waiting:
  that table is keyed by a pulled seq and holds a sealed row; a local
  edit has neither, and its missing history is behind the edit's own
  root, which no pull brings. It would wait for good.
a table or column of its own for local waiting parts:
  the same, plus a schema change for a case no caller can reach.
re-derive the edit from the stored row when it waits:
  the edit exists only in the caller's document; the row cannot give
  it back.
refuse in keepclone-core instead (check the session is not shallow
past the row):
  the invariant is about the row, which only the engine reads in the
  merge's transaction; a check outside it races the pass it guards
  against once F151 lands.
```

## Defaults, open to veto

```yaml
D1 what a pending local import does:
  default: refused with the existing DocumentError::Refused, the
    transaction rolled back
  alternative: a new SyncError variant a caller can branch on. Nothing
    would branch on it: the case is a broken caller contract
D2 the refresh of an open note (notes.rs:511-517), which also reads
  only `applied`:
  default: untouched; the trap names it with the same argument. A
    pending answer there lags the view and loses nothing from the row
  alternative: refuse it too, or reopen the session afresh as a reset
    does. Either makes an unreachable case answer on every tick
D3 B136:
  default: stays separate (v2.1, a decode's cost, its own test through a
    real command) and gains depends_on B050. The lead edits B136's meta
  alternative: fold it in, putting the copy back on `!applied`; one
    line here, but B136's AC wants a real command and B117's counts
D4 seal.rs:354-356, "a row of the record is held or waits inside its
  document", which B143 made untrue:
  default: reworded here ("held or waiting beside it"), one doc comment
  alternative: left for a sweep. ADR-0028:117 says the same and is the
    maintainer's (finding, not this task)
```

## Files to Modify

```yaml
core/crates/keepclone-sync/src/engine.rs:
  merge_edit reads `pending` first and refuses; its doc comment says a
  local edit's import never waits and points at the trap; the comment
  at the `!applied` return says what the return now means; the two
  tests (step 2) in the existing `mod tests` (:1276), beside the kept
  copy's tests
core/crates/keepclone-sync/src/seal.rs:
  kind_for's doc comment (D4)
core/doc/architecture/sync.md:
  a new trap section after "A row waiting on its history is kept beside
  the document, never in it"
```

## Task Checklist

1. **Baseline** at the branch point: `cargo fmt --check`, `cargo clippy
   --all-targets -- -D warnings`, `cargo test` (counts recorded).
2. **Reproduce first**, in `engine.rs`'s tests, red at the base:
   - `a_local_edit_that_would_wait_on_history_the_row_lacks_is_refused`:
     an edit exported from a document shallow at a root the stored row
     lacks. The claim is that at the base the write answers `Ok` and
     the row does not hold the edit, and that after the change it
     answers `Refused` with the row's bytes and `due_at` unchanged.
   - `a_local_edit_that_would_apply_in_part_stores_none_of_it`: the same
     with part of the edit applicable (a second peer's change on the
     row's own history). The claim is that at the base the row is
     rewritten holding that part only, and that after the change
     nothing is stored.
   Record both red outputs in the log. If Loro answers either shape
   with an error rather than `pending` (see Risks), record that, keep
   the test as a pin of the error, and say so in the result.
3. `merge_edit`: `pending` first, `Refused`, the comments.
4. `seal.rs` doc comment (D4).
5. The trap (Documentation), then the gate.

## Documentation

```yaml
core/doc/architecture/sync.md, new section:
  heading: "A local edit's import never waits, and is refused if it does"
  trap.binds:
    - core/crates/keepclone-sync/src/engine.rs
    - core/crates/keepclone-core/src/account/notes.rs
  prose: the description's argument, in short. Loro's update export
    from a shallow document leaves out what is before its root, which
    is the only way a local delta can wait; each caller's edited
    document descends from the row; the fork-reset window and
    refresh_after; F151 must keep that window shut; why a waiting local
    part has nowhere to go (sync_waiting is keyed by a pulled seq); the
    refresh reads only `applied` for the same reason (D2)
```

No ADR changes. ADR-0040 r7 is about a delta from another device, and it
stands. ADR-0028:117 is reported as a finding and left alone.

## Boundaries

- **No message, status, wire or shell change.** No new `SyncError` or
  `DocumentError` variant, no change to `keepclone-core`'s application
  messages, nothing in `mobile/`.
- **B143's tables and paths stay as they are.** `sync_waiting`,
  `store.rs`, `apply.rs` and migrations are untouched. No hole needs a
  column.
- **The kept copy's rules stay as they are.** `KeptDocuments`,
  `Kept::held_as` and the `!applied` early return keep their behaviour,
  including not putting the copy back (B136).
- **`keepclone-core` code is untouched.** `refresh_open_note` stays
  (D2); `notes.rs` gains only the trap's binding, which is doc.
- **`keepclone-document` is untouched**: `ImportOutcome`, `import`,
  `for_editing` and its guard.

## Definition of done

```sh
cd core && cargo fmt --check                                # clean
cd core && cargo clippy --all-targets -- -D warnings        # clean
cd core && cargo test                                       # all green; base count + 2
cd core && cargo test -p keepclone-sync --lib a_local_edit_that_would   # 2 passed
grep -n "pending" core/crates/keepclone-sync/src/engine.rs  # merge_edit reads outcome.pending
grep -n "waits inside its" core/crates/keepclone-sync/src/seal.rs       # nothing
cairn context core/crates/keepclone-sync/src/engine.rs      # lists "A local edit's import never waits, and is refused if it does"
cairn context core/crates/keepclone-core/src/account/notes.rs   # lists the same trap
```

Step 2's tests are run red at the base, and their output goes in the
log. No live run and no device step: nothing a person sees changes.

## Risks

- **Building the reproduction.** Loro keeps a shallow document's root
  change in its oplog, so an export from it carries that root change,
  and the root's own dependencies decide whether the import waits. The
  stored row has to lack history *behind* the edit's root change, not
  just the root. If no shape answers `pending`, the refusal branch can
  only be reached by a Loro change, and step 2's fallback applies. What
  would show it: the test answers `Err(BehindCheckpoint)` or applies.
- **A caller that relied on the silent `Ok`.** None is known. Any test
  that starts failing with `Refused` would show one, and that is a
  broken invariant to report, not a test to loosen.
- **F151** changes when the refresh runs. This task's refusal is what
  makes a regression there loud. The trap names the window so F151's
  preparation reads it (`cairn context engine.rs`).
