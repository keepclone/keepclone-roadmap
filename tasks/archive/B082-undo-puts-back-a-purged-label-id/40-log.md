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
- **The labels record is reached through F128's
  `Account::labels_snapshot`**, so the account's `labels.rs` is
  unchanged. A `purged_label_ids` pass-through written there first went
  once F128 landed (review item).
- **`keepclone-document/tests/account_records.rs` holds a unit test of
  `purged_among`** (review item). It is not in the plan's file list.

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
| `undoing_a_removal_after_a_purge_puts_no_id_of_the_label_back` | `edit_note`: `labels.filter(\|_\| edit.changed)` → `labels.filter(\|_\| false)` (strip dropped) | FAILED, both ids put back |
| `undoing_a_removal_after_a_purge_pulled_from_elsewhere_puts_no_id_back` | same | FAILED (5/5 before the review round) |
| `redoing_an_add_after_a_purge_puts_no_id_of_the_label_back` | `edit_note`'s arm `NoteOperation::Undo \| NoteOperation::Redo` → `NoteOperation::Undo` (strip on Undo only) | FAILED, the only one red |
| `the_undo_after_a_spent_one_reaches_the_edit_before_it_and_no_id` | `Session::strip_labels`: `commit_outside_undo()` → `commit()` (strip inside undo) | FAILED, title "oat milk" (B080's `an_edit_made_before_a_purge_…` red too) |
| `one_undo_puts_back_a_merged_label_an_open_note_lost_and_one_redo` | `strip_purged_labels`: `labels.purged_among(&session.document().labels())` → `session.document().labels()` (strip every carried id) | FAILED, chips `[]` not `["work"]`; the unknown-id and trashed guards red too |
| `an_id_the_labels_record_does_not_know_comes_back_with_its_undo` | `Labels::purged_among`: `.filter(\|id\| self.ends_at_purge(id))` → `.filter(\|id\| self.resolve(id).is_none())` | FAILED, the only one red |
| `a_trashed_label_taken_off_comes_back_with_its_undo_and_its_restore` | `ends_at_purge`: `Some((_, LabelEntry::Purged))` → `Some((_, LabelEntry::Purged \| LabelEntry::Trashed { .. }))` (a chain ending at Trashed counts as purged) | FAILED, chips `[]` not `["work"]` |
| `only_ids_whose_chain_ends_at_a_purge_are_purged_among_those_asked` | same | FAILED, `{gone, kept, to-gone, to-kept}` not `{gone, to-gone}` |

The first three rows and the fifth were run again on the code after
the review round; the fourth and sixth touch code the round did not
change. Every mutation reverted; the diff holds none of them.

## Review round (verdict accept, four items)

1. A trashed label's id survives an undo and shows once restored,
   pinned through `Command`, and `purged_among` has its own unit test
   over purged, trashed, an alias to each, and an unknown id.
2. `resolve` and `ends_at_purge` share `Labels::chain_end`, the one
   walk of an alias chain: a change to how an alias resolves (B081)
   reaches both. `resolve` behaves as before; the whole suite is green.
3. The own-write trap binds the document crate's `account/labels.rs`;
   `cairn context` on it lists the trap.
4. `edit_note` reads the labels record before the rewind. Read after
   it, a failed read left the session undone, the press refused, and
   the restored id written by the next edit. Not pinned: `Account`
   holds a concrete SQLite `Storage` and no test double can fail the
   read.

After the round, sources touched: fmt clean, clippy clean, `cargo test`
exit 0 with all 74 suites ok, the generated-files check against 43350c6
prints nothing.

## Rebased onto 43350c6 (F128)

One conflict, in `tests/application.rs`: F128's `LabelsCarried` block
and this task's were both appended after B080's test. Both are kept.
Git counted the file's final `}` as common to both blocks, so F128's
last test got its closing brace back by hand. The docs merged cleanly;
`application-api.md` holds F128's label paragraphs and this task's
purge sentence. No helper name is defined twice.

Seam: F128's `Account::labels_snapshot` answered the same `Labels` the
`purged_label_ids` pass-through built. The review round folded it in:
`edit_note` takes the snapshot, and the pass-through is gone.

After the rebase, sources touched: fmt clean, clippy clean, `cargo
test` exit 0 with all 74 suites ok, and the generated-files check
against 43350c6 prints nothing.
