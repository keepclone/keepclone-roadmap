# B082 — plan

## Analysis

- `Account::edit_note` (`account/notes.rs`) runs `NoteOperation::Undo`
  / `Redo` on the session and writes the record. `Session::undo`
  reverts Loro's newest step and runs the untick repair; it knows no
  labels record. A note's labels are an add-wins set of `<id>/<tag>`
  keys (`loro/sets.rs`); Loro's undo of a delete inserts the key again.
- `purge_label` strips open notes by `Session::strip_labels` (B080),
  one commit outside undo: redo is not cleared, the step stays.
- `Labels::resolve` is `None` for purged, unknown and broken chains
  alike: it cannot tell a purge from a label not pulled yet.
- Readers of carried ids on main (`names_of`, `label_names`, the label
  filter) all go through `resolve_label`: the stray id draws nothing.

## Implementation Strategy

In `edit_note`, after an `Undo` or `Redo` ran and before the one
`write_note`: ask the labels record which of the note's carried ids end
at `purged` (own entry or alias chain), and pass them to
`Session::strip_labels`; `Labels` gains that read, the session nothing.

Rejected: a skipped or emptied step (Loro cannot drop or filter one
step); a strip in `Session::undo` (it holds no labels record); a strip
of every id that resolves to nothing (takes a label not yet pulled off
the note); leaving it (a stray id on every device, against ADR-0018).

## Open to veto

| Default | Alternative |
| --- | --- |
| Strip only ids ending at `purged` | every id resolving to nothing |
| An undo whose step was only purged ids is spent, shows nothing | undo again to the step below |
| Reply of that press stays as Loro says (`changed: true`) | report `changed: false` |
| Strip runs on undo and redo only, not on import | also after a pass (see Risks) |

## Files to Modify

- `core/crates/keepclone-document/src/account/labels.rs` — the read
  "which of these ids end at a purge".
- `core/crates/keepclone-core/src/account/notes.rs` — the strip after
  a rewind, in the same write.
- `core/crates/keepclone-core/src/account/labels.rs` — a `pub(super)`
  pass-through beside `carried_label_ids` (`labels_view` is private).
- `core/doc/architecture/application-api.md` — the purge paragraph.
- `core/crates/keepclone-core/tests/application.rs` — the tests, beside
  B080's `an_edit_made_before_a_purge_…`.
- `core/doc/architecture/document.md` — the own-write trap: undo across
  a purge, and why keyed on `purged`; add `account/notes.rs` to its
  `binds`.

## Task Checklist

- [x] Baseline: status check; the three reproductions written, red.
- [x] `Labels`: the purged-ids read, alias chains included.
- [x] `edit_note`: strip after `Undo` / `Redo`, one write.
- [x] Guards: each red under its mutation, then green.
- [x] `document.md` trap updated, no narration; done gate.

## Load-bearing tests (mutation a reviewer repeats)

| Claim | Mutation that must turn it red |
| --- | --- |
| RemoveLabel, local purge, Undo: no id of the label on the stored note | drop the strip in `edit_note` |
| same, purge pulled from another device | drop the strip in `edit_note` |
| AddLabel, Undo, purge, Redo: no id on the stored note (a redo of the undone removal re-deletes and cannot fail; see log) | strip on `Undo` only |
| a title edit before the removal is the next undo, and brings no id | commit the strip inside undo |
| a live label's removal undoes, label back | strip every carried id |
| an id the record does not know survives an undo | key the strip on `resolve(..).is_none()` |

## Boundaries

- Core only: `keepclone-document`'s `Labels` read and the account's
  note/label paths. No `Command`, `Reply` or message change, so no
  binding regeneration; runs beside the slot on the shared cargo
  target.
- `Session::strip_labels`, `remove_labels`, `undo`/`redo` and
  `commit_outside_undo` keep their contracts; the strip is no undo step.
- `purge_label`, `repair_purged` and the purge marker stay as they are.
- No strip on import or on stored notes (Risks; out of scope).

## Definition of done

```sh
cd core && cargo fmt --check
cd core && CARGO_TARGET_DIR={keepclone}/keepclone/core/target \
  cargo clippy --all-targets -- -D warnings
cd core && CARGO_TARGET_DIR={keepclone}/keepclone/core/target \
  cargo test
git status --porcelain core/bindings/flutter mobile/packages   # nothing
```

Sources touched before the first cargo run (shared target).

## Risks

- B086 (in progress) edits `account/notes.rs`; B075, B076, B081 (ready)
  edit the document crate's `labels.rs`. Rebase conflicts, small.
- B081 may change how an alias resolves; the purged read follows it.
- An id put onto a note concurrently with its purge (an add or undo on
  a device that had not pulled it) is not stripped by this task.
