# Plan — B080

## Analysis

The code is in `10-description.md`'s Context. Beyond it:
`editor::remove_label` commits (`finish`), so there is no pending-only
removal; `commit_outside_undo` is composed into both stacks like an
import, redo kept (document.md trap).

## Decided here: should undo bring a purged label's ids back?

| | after a label is deleted for good, the note's undo | |
| --- | --- | --- |
| A | one group: a press that shows nothing, and writes purged ids back onto the note on every device | dead step, once |
| **B** | commit outside undo: the next press takes back the person's own last edit | **taken** |
| C | a dead press per id | the bug |

A note's undo is about the person's edits to it (ADR-0039 r9); the
label went from the labels screen. Keep's note undo never reaches a
label delete, nor did the old client's. A wastes a press and undoes
ADR-0018's strip. No ADR changes.

## Implementation Strategy

1. `editor::strip_labels(document, ids) -> Result<bool, _>`:
   `document.remove_label` for each id the note carries, no commit (as
   `untick_items_holding_unticked_rows`).
2. `Session::strip_labels(ids)`: commit anything pending first (the
   trap), strip, `commit_outside_undo` when changed. Not through `run`:
   a purge is no edit at the caret; toggle and armed edit stay.
3. The open loop: one `strip_labels(&carried)` per session; stored
   branch unchanged. Rejected: `remove_labels` (A); a commit per id.

## Files to Modify

```yaml
keepclone-document: src/editor/text.rs, src/session.rs, tests/session.rs
keepclone-core:     src/account/labels.rs (loop, doc), tests/application.rs
core/doc/architecture/document.md: the one-commit rule's "no operation"
  sentence, the set-operation table, and trap "A write the session
  makes on its own has to be kept out of undo": the purge, second case
core/doc/architecture/application-api.md: the purge paragraph says
  what undo does on an open note, and why
```

## Task Checklist

- [ ] Baseline: the done gate, before any edit
- [ ] Tests 1-3 first; 1-2 seen red on 2bf9507's loop
- [ ] `strip_labels` (editor, session), the open loop; green
- [ ] Each mutation below alone: seen red, reverted; then docs, gate

## Load-bearing tests (claim; mutation a reviewer repeats)

Fixtures as `one_undo_puts_back_a_merged_label_an_open_note_lost_and_
one_redo`. Trash the label before `PurgeLabel`, so the tests hold
whichever of B075 and B080 lands first. Read ids on
`Account::note(..).labels`: a purged id draws no chip.

| # | claim | mutation |
| --- | --- | --- |
| 1 | open note, both ids, nothing to undo; purge: no undo step, and `Undo` brings back neither id | the loop calls `remove_labels` (A); today's loop |
| 2 | title typed, purge: one `Undo` takes the typing back and no id; one `Redo` the typing, no id | `commit()` for `commit_outside_undo` |
| 3 | `strip_labels` over ids not carried: false, no commit | answer true / always commit |
| 4 | existing purge tests (`account_sync.rs` :171, :227; `account_records.rs`) green | skip the open loop: :171 red |

Not load-bearing: a purge inside a typing step leaves that step one
`Undo`, bringing back no id. If Loro folds the strip into the group,
end the typing step before the commit, and log which.

## Boundaries

- Core only; nothing in `mobile/` or `frontend/`. No change to
  `Command`, `Reply`, `Failure`, `CoreEvent`, `api.rs` or generated
  files; if one proves needed, stop and say so (runs-alone slot).
- Unchanged: purge's stored branch, `editor::remove_labels`,
  `Session::remove_labels`, `Labels::purge`/`carried_ids`,
  `keep_ticked_items_whole`, and `application/labels.rs` (B075's
  `Application::purge_label`). `undo_manager` stays the one builder.
- Seam with B075: only `application-api.md`'s purge paragraph is
  shared; a text merge, either order.

## Definition of done

```sh
export CARGO_TARGET_DIR={keepclone}/agent2/core/target
touch core/crates/keepclone-core/src/account/labels.rs \
  core/crates/keepclone-document/src/session.rs \
  core/crates/keepclone-crypto/src/lib.rs   # shared target (B051 log)
cd core && cargo fmt --check                              # clean
cd core && cargo clippy --all-targets -- -D warnings      # clean
cd core && cargo test                                     # all green
git diff --stat 2bf9507 -- core/bindings \
  mobile/packages/keepclone_core/lib/src/rust  # nothing; rebased: its base
```

## Open to veto

| # | default taken | the other way |
| --- | --- | --- |
| V1 | B: on an open note, purge's removal outside undo | A: one undo group |
| V2 | one commit for all ids | one per id |
| V3 | `strip_labels` (the old client's word) | `remove_labels_outside_undo` |
| V4 | toggle, armed edit kept, as on an import | through `run`: dropped |

## Risks

Undoing the person's own earlier `RemoveLabel` of the label puts a
purged id back (Loro re-inserts the key); invisible, outside scope.
