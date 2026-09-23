# B082 — log

## Baseline (8b7b5c6, before the first edit)

```text
cargo fmt --check                          exit 0
cargo clippy --all-targets -- -D warnings  exit 0
cargo test                                 every suite ok, 0 failed
git status --porcelain core/bindings/flutter mobile/packages   (nothing)
```

The plan was written against ccc4f46; B077 (`move_after`, rank.rs) and
B086 landed since. Neither touches `edit_note`; no conflict.

## Reproductions, red on 8b7b5c6 with no code change

```text
undoing_a_removal_after_a_purge_puts_no_id_of_the_label_back   FAILED
  the undo put back {<survivor>, <alias>}
undoing_a_removal_after_a_purge_pulled_from_elsewhere_puts_no_id_back
                                                               FAILED
redoing_an_add_after_a_purge_puts_no_id_of_the_label_back      FAILED
  the redo put back {<label>}
the_undo_after_a_spent_one_reaches_the_edit_before_it_and_no_id FAILED
an_id_the_labels_record_does_not_know_comes_back_with_its_undo  ok
```

## Plan corrections

- **The redo test redoes an add, not the undone removal.** The
  acceptance criterion reads "a Redo after that leaves none either".
  After the undo of a removal, the redo stack holds that removal: a
  redo deletes keys already stripped and inserts nothing, so it cannot
  turn red under the plan's mutation "strip on Undo only". The redo
  that can bring a purged id back is one redoing an insert: AddLabel,
  Undo, purge, Redo. That is the test, and it is red under the
  mutation.
- **The live-label guard is B080's existing test**,
  `one_undo_puts_back_a_merged_label_an_open_note_lost_and_one_redo`:
  it already claims that a live label's removal undoes and puts the
  label back, and turns red under "strip every carried id". No second
  test says the same.
- **`keepclone-core/src/account/labels.rs` gains a `pub(super)` read**,
  `purged_label_ids`, beside `carried_label_ids`: `labels_view` is
  private to that module, so `notes.rs` reaches the labels record the
  way `set_note_label` already does. Not in the plan's file list.

## The pulled-purge test raced the label merge

First written with the phone pulling straight after `a_merged_label`,
the pulled-purge test failed about 6 runs in 20 on the fix. A print of
the laptop's labels in a failing run: the survivor `Purged`, the alias
`Active { name: "work" }`. The collapse writes `a_merged_label` makes
were not yet sealed and pushed when the fresh phone pulled, so in
those runs the phone purged the survivor while the alias was, from its
side, a live label of its own. That is the arrangement, not the strip:
the alias's chain does not end at a purge, so it rightly stays. The
test settles the merge first (the clock past the cadence, a pass on
the laptop) and was then green 30 runs in 30, and red 5 in 5 with the
strip dropped. Whether a live alias under a purged label's name is
reachable outside a test is noted in the result's follow-up.

## Load-bearing tests, each seen red under its mutation

| Test | Mutation | Seen |
| --- | --- | --- |
| `undoing_a_removal_after_a_purge_puts_no_id_of_the_label_back` | `edit_note`: `if rewinds && edit.changed` → `if false && …` (strip dropped) | FAILED, both ids put back |
| `undoing_a_removal_after_a_purge_pulled_from_elsewhere_puts_no_id_back` | same | FAILED 5/5 |
| `redoing_an_add_after_a_purge_puts_no_id_of_the_label_back` | `rewinds = matches!(operation, NoteOperation::Undo)` (strip on Undo only) | FAILED, the only one red |
| `the_undo_after_a_spent_one_reaches_the_edit_before_it_and_no_id` | `Session::strip_labels`: `commit_outside_undo()` → `commit()` (strip inside undo) | FAILED, title "oat milk" (B080's `an_edit_made_before_a_purge_…` red too) |
| `one_undo_puts_back_a_merged_label_an_open_note_lost_and_one_redo` | `strip_purged_labels`: `strip_labels(&purged)` → `strip_labels(&carried)` (strip every carried id) | FAILED, chips `[]` not `["work"]`; unknown-id guard red too |
| `an_id_the_labels_record_does_not_know_comes_back_with_its_undo` | `Labels::purged_among`: `.filter(\|id\| self.ends_at_purge(id))` → `.filter(\|id\| self.resolve(id).is_none())` | FAILED, the only one red |

Every mutation reverted; the diff holds none of them.

## Rebased onto 43350c6 (F128)

One conflict, in `tests/application.rs`: F128's `LabelsCarried` block
and this task's were both appended after B080's test. Both are kept.
Git counted the file's final `}` as common to both blocks, so F128's
last test got its closing brace back by hand. The docs merged cleanly;
`application-api.md` holds F128's label paragraphs and this task's
purge sentence. No helper name is defined twice.

Seam, not acted on: F128's `Account::labels_snapshot` answers the same
`Labels` the `purged_label_ids` pass-through builds (one `labels_view`
read each). `strip_purged_labels` could call
`labels_snapshot()?.purged_among(..)` and drop the pass-through; there
is no difference in behaviour, and `purged_among` stays either way.

After the rebase, sources touched: fmt clean, clippy clean, `cargo
test` exit 0 with all 74 suites ok, and the generated-files check
against 43350c6 prints nothing.
